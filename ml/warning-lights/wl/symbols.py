"""Symbol art: checked SVGs in art/, rendered to tight white-on-alpha RGBA masks.

art/index.yaml lists, per class, 2-4 style variants (an SVG + a style), and the
SVGs used for unlabelled look-alike negatives. Every SVG under art/ passed
`check_svg` before it was committed (downloads live in raw/art/ until then).

Ink is darkness over white: an SVG is rendered on white, so black shapes are
ink and white shapes cut holes, whatever colours the drawing uses.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ART_DIR = Path(__file__).resolve().parents[1] / "art"
BASE = 384  # base mask resolution (longest side), styles are applied here
STYLES = ("plain", "bold", "thin", "outline", "plus_off")

_BAD_TAGS = re.compile(rb"<\s*(script|foreignObject|iframe|object|embed|audio|video|image|feImage|"
                       rb"handler|listener|animate\w*|set)\b", re.IGNORECASE)
_EVENT_ATTR = re.compile(rb"\son[a-z]+\s*=", re.IGNORECASE)
_HREF = re.compile(rb"(?:xlink:)?href\s*=\s*([\"'])(.*?)\1", re.IGNORECASE | re.DOTALL)
_URL = re.compile(rb"url\(\s*['\"]?\s*([^)'\"\s]*)", re.IGNORECASE)


def check_svg(data: bytes) -> None:
    """Raise ValueError unless `data` is a plain, self-contained SVG: no scripts, event
    handlers, entities/DTDs, stylesheets, embedded documents or references outside the file."""
    if b"<svg" not in data:
        raise ValueError("not an SVG")
    if re.search(rb"<!DOCTYPE|<!ENTITY", data, re.IGNORECASE):
        raise ValueError("DTD/entities not allowed")
    if re.search(rb"<\?xml-stylesheet|@import", data, re.IGNORECASE):
        raise ValueError("external stylesheets not allowed")
    m = _BAD_TAGS.search(data)
    if m:
        raise ValueError(f"element <{m.group(1).decode()}> not allowed")
    if _EVENT_ATTR.search(data):
        raise ValueError("event handler attributes not allowed")
    for m in _HREF.finditer(data):
        if not m.group(2).strip().startswith(b"#"):
            raise ValueError(f"external reference {m.group(2)[:60]!r} not allowed")
    for m in _URL.finditer(data):
        if not m.group(1).startswith(b"#"):
            raise ValueError(f"external url() {m.group(1)[:60]!r} not allowed")


@lru_cache(maxsize=1)
def _index() -> dict:
    return yaml.safe_load((ART_DIR / "index.yaml").read_text(encoding="utf-8"))


def variants(symbol_id: str) -> list[dict]:
    """The class's style variants: [{file, style}, ...] (2-4 of them)."""
    return list(_index()["classes"][symbol_id])


def negative_art() -> list[str]:
    """SVGs of real dashboard symbols that are not detector classes (lit look-alikes)."""
    return list(_index().get("negatives", []))


def all_art_files() -> list[str]:
    files = {v["file"] for vs in _index()["classes"].values() for v in vs}
    files |= set(negative_art())
    return sorted(files)


def _render_svg(path: Path) -> np.ndarray:
    """Ink mask (float32 0..1) with longest side BASE, cropped tight."""
    import io

    import cairosvg

    data = path.read_bytes()
    check_svg(data)
    probe = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data, unsafe=False)))
    scale = (BASE * 2) / max(probe.size)
    png = cairosvg.svg2png(bytestring=data, scale=scale, unsafe=False, background_color="white")
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    lum = np.asarray(Image.alpha_composite(white, im).convert("L"), dtype=np.float32) / 255.0
    ink = 1.0 - lum
    # a drawing on its own background plate (grey square, black disc): ink is the
    # difference from the plate, whichever way round
    ring = np.concatenate([ink[0], ink[-1], ink[:, 0], ink[:, -1]])
    ink = np.abs(ink - float(np.median(ring)))
    top = float(np.percentile(ink[ink > 0.05], 95)) if (ink > 0.05).any() else 1.0
    ink = np.clip(ink / max(top, 0.08), 0, 1)
    # drop faint marks that are not the symbol (ISO 7000 frame corners, guide lines)
    import cv2

    n, lab, stats, _ = cv2.connectedComponentsWithStats((ink > 0.04).astype(np.uint8), connectivity=8)
    peak = np.zeros(n, np.float32)
    np.maximum.at(peak, lab.ravel(), ink.ravel())
    H, W = ink.shape
    e = 0.04 * max(H, W)
    x, y, w, h, area = stats[:, 0], stats[:, 1], stats[:, 2], stats[:, 3], stats[:, 4]
    at_edge = (x < e) | (y < e) | (x + w > W - e) | (y + h > H - e)
    tiny = area < 0.002 * H * W
    keep = (peak >= 0.55) & ~(at_edge & tiny)
    keep[0] = False
    ink = np.where(keep[lab], ink, 0.0).astype(np.float32)
    return _crop(ink)


def _crop(m: np.ndarray, thr: float = 0.08) -> np.ndarray:
    ys, xs = np.nonzero(m > thr)
    if len(xs) == 0:
        raise ValueError("empty symbol")
    m = m[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    return np.clip(m, 0, 1).astype(np.float32)


def _disk(r: int):
    import cv2

    r = max(1, int(round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _off_text(width: int) -> np.ndarray:
    """'OFF' in the stroke style of the drawings, as a mask `width` px wide."""
    import cv2

    h = int(width * 14 / 38)
    sw = max(2, int(h * 0.16))
    pad = sw
    canvas = np.zeros((h + 2 * pad, width + 2 * pad), np.uint8)
    k = h / 14.0
    glyphs = {"O": [[(3, 0), (7, 0), (10, 3), (10, 11), (7, 14), (3, 14), (0, 11), (0, 3), (3, 0)]],
              "F": [[(10, 0), (0, 0), (0, 14)], [(0, 7), (7, 7)]]}
    for i, ch in enumerate("OFF"):
        for line in glyphs[ch]:
            pts = np.array([[pad + (i * 14 + x) * k, pad + y * k] for x, y in line], np.float32)
            cv2.polylines(canvas, [np.round(pts * 4).astype(np.int32)], False, 255, sw, cv2.LINE_AA, shift=2)
    return canvas.astype(np.float32) / 255.0


def _style(m: np.ndarray, style: str) -> np.ndarray:
    import cv2

    s = max(m.shape)
    if style == "plain":
        out = m
    elif style == "bold":
        out = cv2.dilate(m, _disk(s * 0.014))
    elif style == "thin":
        out = cv2.erode(m, _disk(s * 0.009))
        if out.sum() < 0.55 * m.sum():
            out = cv2.erode(m, _disk(s * 0.004))
    elif style == "outline":
        inner = cv2.erode(m, _disk(s * 0.035))
        out = np.clip(m - inner, 0, 1)
    elif style == "plus_off":
        off = _off_text(int(m.shape[1] * 0.75))
        gap = int(0.08 * m.shape[0])
        w = max(m.shape[1], off.shape[1])
        out = np.zeros((m.shape[0] + gap + off.shape[0], w), np.float32)
        out[: m.shape[0], (w - m.shape[1]) // 2 : (w - m.shape[1]) // 2 + m.shape[1]] = m
        out[m.shape[0] + gap :, (w - off.shape[1]) // 2 : (w - off.shape[1]) // 2 + off.shape[1]] = off
    else:
        raise ValueError(f"unknown style {style!r}")
    out = _crop(out)
    # back to BASE on the long side
    h, w = out.shape
    k = BASE / max(h, w)
    return cv2.resize(out, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)


@lru_cache(maxsize=512)
def _base(file: str, style: str) -> np.ndarray:
    m = _style(_svg_mask(file), style)
    m.setflags(write=False)
    return m


@lru_cache(maxsize=256)
def _svg_mask(file: str) -> np.ndarray:
    return _render_svg(ART_DIR / file)


def mask(file: str, style: str, size_px: int, aspect: float = 1.0, mirror: bool = False) -> np.ndarray:
    """Float mask, longest side size_px (after `aspect` = x stretch), tight."""
    import cv2

    b = _base(file, style)
    h, w = b.shape
    w2 = w * aspect
    k = size_px / max(h, w2)
    out = cv2.resize(b, (max(1, round(w2 * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    if mirror:
        out = out[:, ::-1].copy()
    return out


def render_symbol(symbol_id: str, variant: int, size_px: int, mirror: bool = False) -> Image.Image:
    """White RGBA with the symbol's shape as alpha, longest side size_px, cropped tight."""
    v = variants(symbol_id)[variant]
    return to_rgba(mask(v["file"], v["style"], size_px, mirror=mirror))


def to_rgba(m: np.ndarray) -> Image.Image:
    a = (np.clip(m, 0, 1) * 255 + 0.5).astype(np.uint8)
    rgba = np.dstack([np.full_like(a, 255)] * 3 + [a])
    return Image.fromarray(rgba, "RGBA")


def sanitise_svg(data: bytes) -> bytes:
    """Strip the parts of a downloaded SVG that are never needed to draw it (a standard
    external-DTD DOCTYPE, comments, <metadata>, editor namespaces' elements), then check it.
    A DOCTYPE with an internal subset is not stripped: check_svg rejects it."""
    data = re.sub(rb"<!DOCTYPE\s+svg\s+PUBLIC\s+\"[^\"]*\"\s+\"[^\"]*\"\s*>", b"", data, flags=re.IGNORECASE)
    data = re.sub(rb"<!--.*?-->", b"", data, flags=re.DOTALL)
    data = re.sub(rb"<metadata\b.*?</metadata\s*>", b"", data, flags=re.DOTALL | re.IGNORECASE)
    data = re.sub(rb"<(sodipodi|inkscape):[\w-]+\b[^>]*?/>", b"", data)
    data = re.sub(rb"<(sodipodi|inkscape):([\w-]+)\b.*?</\1:\2\s*>", b"", data, flags=re.DOTALL)
    check_svg(data)
    return data
