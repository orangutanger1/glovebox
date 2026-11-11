"""Backgrounds: procedurally drawn instrument clusters (no downloads needed) and
freely licensed cluster photos.

A background is a `Scene`: the image (float RGB 0..1) plus `strips`, the places a
real cluster puts its tell-tales (rows between and inside dials, bars along the
top and bottom of the cluster, the edge of an LCD panel). The compositor fills
strips with lit symbols, unlit ghosts and look-alikes.

Procedural clusters: analogue (1-4 dials with ticks, numerals, needles, hubs,
an optional LCD with odometer/clock/temperature), digital (TFT arcs and a big
speed readout) and segment-LCD clusters, each by day (printed markings, low
contrast, glass sheen) or night (backlit markings with a soft glow). Never AI
generated: generated dashboards invent symbols that become wrong labels.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SS = 2  # supersampling for markings

BACKLIGHTS = {
    "white": (0.93, 0.95, 1.0),
    "orange": (1.0, 0.42, 0.10),
    "red": (1.0, 0.16, 0.10),
    "ice": (0.55, 0.80, 1.0),
    "amber": (1.0, 0.66, 0.20),
    "green": (0.45, 1.0, 0.55),
}


@dataclass
class Strip:
    """A row (horizontal) or column of tell-tale positions: cells of `cell` px along the
    line from (x0, y0) to (x1, y1)."""
    x0: float
    y0: float
    x1: float
    y1: float
    cell: float
    where: str = "row"


@dataclass
class Scene:
    image: np.ndarray  # H x W x 3 float32, 0..1
    strips: list
    night: bool
    face: float  # typical luminance where symbols sit
    kind: str
    licence: str = "CC0"
    attribution: str = ""
    extra: dict = field(default_factory=dict)


@lru_cache(maxsize=64)
def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.load_default(size=max(6, int(size)))


def _noise(rng, H, W, scale: float) -> np.ndarray:
    """Smooth value noise in 0..1, feature size ~ scale px."""
    import cv2

    gh, gw = max(2, int(H / scale) + 2), max(2, int(W / scale) + 2)
    g = rng.random((gh, gw)).astype(np.float32)
    return cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def _plastic(rng, H, W, level: float) -> np.ndarray:
    """Dashboard plastic: dark, slightly warm or cool, grain and soft gradients."""
    tint = np.array([1.0, 1.0, 1.0], np.float32) + rng.uniform(-0.06, 0.06, 3).astype(np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    grad = 1.0 + rng.uniform(-0.5, 0.5) * (y - 0.5)
    lowf = 0.75 + 0.5 * _noise(rng, H, W, max(H, W) / rng.uniform(2, 5))
    grain = 1.0 + 0.12 * (rng.random((H, W)).astype(np.float32) - 0.5)
    base = level * grad * lowf * grain
    return np.clip(base[..., None] * tint[None, None, :], 0, 1).astype(np.float32)


class _Canvas:
    """Supersampled drawing layers: `plate` (opaque paint, RGBA) and `light`
    (backlit markings, RGB) at SS x the output size."""

    def __init__(self, W, H):
        self.W, self.H = W, H
        self.plate = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        self.light = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
        self.dp = ImageDraw.Draw(self.plate)
        self.dl = ImageDraw.Draw(self.light)

    @staticmethod
    def c8(c, a=None):
        t = tuple(int(max(0, min(1, v)) * 255 + 0.5) for v in c)
        return t if a is None else t + (int(a * 255),)

    def finish(self):
        plate = np.asarray(self.plate.resize((self.W, self.H), Image.BOX), dtype=np.float32) / 255.0
        light = np.asarray(self.light.resize((self.W, self.H), Image.BOX), dtype=np.float32) / 255.0
        return plate, light


def _over(img, plate):
    a = plate[..., 3:4]
    img *= 1 - a
    img += plate[..., :3] * a


def _blur(a, s):
    import cv2

    return cv2.GaussianBlur(a, (0, 0), sigmaX=s, sigmaY=s)


def _draw_dial(cv: _Canvas, rng, cx, cy, R, night, mark_c, face_c, needle_c, numbers, small=False):
    s = SS
    X, Y, r = cx * s, cy * s, R * s
    # chrome / painted ring and the face
    if rng.random() < 0.6:
        ring = rng.uniform(0.18, 0.45) if not night else rng.uniform(0.05, 0.14)
        w = max(2, int(r * rng.uniform(0.03, 0.07)))
        cv.dp.ellipse([X - r - w, Y - r - w, X + r + w, Y + r + w], fill=cv.c8((ring,) * 3, 1))
        cv.dp.ellipse([X - r - w * 0.4, Y - r - w * 0.4, X + r + w * 0.4, Y + r + w * 0.4],
                      fill=cv.c8((ring * 1.4,) * 3, 1))
    cv.dp.ellipse([X - r, Y - r, X + r, Y + r], fill=cv.c8(face_c, 1))
    start, sweep = rng.choice([(225, 270), (210, 240), (240, 300)])
    n_major = int(rng.integers(5, 12)) if not small else int(rng.integers(3, 5))
    n_minor = int(rng.choice([1, 2, 4]))
    tick_len = r * rng.uniform(0.08, 0.14)
    lw = max(2, int(r * rng.uniform(0.012, 0.025)))
    target = cv.dl if night else cv.dp
    col = cv.c8(mark_c) if night else cv.c8(mark_c, 1)
    font = _font(r * rng.uniform(0.11, 0.17))
    step = int(rng.choice([10, 20, 1, 30])) if not small else 1
    for i in range(n_major * n_minor + 1):
        a = math.radians(start - sweep * i / (n_major * n_minor))
        major = i % n_minor == 0
        L = tick_len * (1 if major else 0.55)
        x0, y0 = X + (r * 0.93) * math.cos(a), Y - (r * 0.93) * math.sin(a)
        x1, y1 = X + (r * 0.93 - L) * math.cos(a), Y - (r * 0.93 - L) * math.sin(a)
        target.line([x0, y0, x1, y1], fill=col, width=lw if major else max(1, lw // 2))
        if major and numbers and not small:
            v = (i // n_minor) * step
            tx, ty = X + (r * 0.93 - L * 2.6) * math.cos(a), Y - (r * 0.93 - L * 2.6) * math.sin(a)
            target.text((tx, ty), str(v), font=font, fill=col, anchor="mm")
    if small:
        lab = [("E", "F"), ("C", "H"), ("0", "1")][int(rng.integers(0, 3))]
        for k, t in enumerate(lab):
            a = math.radians(start - sweep * k)
            tx, ty = X + r * 0.62 * math.cos(a), Y - r * 0.62 * math.sin(a)
            target.text((tx, ty), t, font=_font(r * 0.25), fill=col, anchor="mm")
    elif rng.random() < 0.7:
        unit = ["km/h", "MPH", "x1000r/min", "RPM x1000", "km/h", "mph"][int(rng.integers(0, 6))]
        target.text((X, Y + r * 0.35 * (1 if rng.random() < 0.5 else -1)), unit, font=_font(r * 0.09),
                    fill=col, anchor="mm")
    # needle: resting at the stop or at a value
    v = 0.0 if rng.random() < 0.55 else rng.uniform(0.05, 0.7)
    a = math.radians(start - sweep * v)
    L = r * rng.uniform(0.75, 0.9)
    nw = max(3, int(r * rng.uniform(0.025, 0.045)))
    tip = (X + L * math.cos(a), Y - L * math.sin(a))
    tail = (X - r * 0.15 * math.cos(a), Y + r * 0.15 * math.sin(a))
    px, py = -math.sin(a) * nw, -math.cos(a) * nw
    poly = [(tail[0] + px, tail[1] + py), (tip[0] + px * 0.3, tip[1] + py * 0.3),
            (tip[0] - px * 0.3, tip[1] - py * 0.3), (tail[0] - px, tail[1] - py)]
    if night:
        cv.dl.polygon(poly, fill=cv.c8(needle_c))
    else:
        cv.dp.polygon(poly, fill=cv.c8(needle_c, 1))
    hub = r * rng.uniform(0.07, 0.13)
    hc = rng.uniform(0.05, 0.2) if not night else rng.uniform(0.02, 0.06)
    cv.dp.ellipse([X - hub, Y - hub, X + hub, Y + hub], fill=cv.c8((hc,) * 3, 1))
    return dict(needle_tip=(tip[0] / s, tip[1] / s), centre=(cx, cy))


def _seg_digits(cv: _Canvas, x, y, h, text, col, night):
    """Seven-segment style digits (odometer, clock) at (x, y) top-left, height h px."""
    segs = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
            "7": "abc", "8": "abcdefg", "9": "abcdfg", ":": ":", "-": "g", " ": ""}
    s = SS
    w = h * 0.5
    t = max(2, int(h * 0.12 * s))
    d = cv.dl if night else cv.dp
    fill = cv.c8(col) if night else cv.c8(col, 1)
    cx = x
    for ch in text:
        X, Y, Wd, Hd = cx * s, y * s, w * s, h * s
        P = {"a": [(X, Y), (X + Wd, Y)], "b": [(X + Wd, Y), (X + Wd, Y + Hd / 2)],
             "c": [(X + Wd, Y + Hd / 2), (X + Wd, Y + Hd)], "d": [(X, Y + Hd), (X + Wd, Y + Hd)],
             "e": [(X, Y + Hd / 2), (X, Y + Hd)], "f": [(X, Y), (X, Y + Hd / 2)], "g": [(X, Y + Hd / 2), (X + Wd, Y + Hd / 2)]}
        if ch == ":":
            r = t * 0.6
            for yy in (Y + Hd * 0.3, Y + Hd * 0.7):
                d.ellipse([X + Wd * 0.2 - r, yy - r, X + Wd * 0.2 + r, yy + r], fill=fill)
            cx += w * 0.6
            continue
        for k in segs.get(ch, ""):
            (a0, b0), (a1, b1) = P[k]
            d.line([a0, b0, a1, b1], fill=fill, width=t)
        cx += w * 1.45


def _lcd(cv: _Canvas, rng, x0, y0, x1, y1, night, strips, extra):
    s = SS
    base = rng.uniform(0.015, 0.05) if night else rng.uniform(0.05, 0.12)
    tint = np.array([0.8, 0.9, 1.1]) if rng.random() < 0.6 else np.array([1.0, 1.0, 1.0])
    cv.dp.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], radius=(y1 - y0) * s * 0.08,
                            fill=cv.c8(np.clip(base * tint, 0, 1), 1))
    col = BACKLIGHTS[["white", "white", "amber", "ice", "orange"][int(rng.integers(0, 5))]]
    if not night:
        col = (0.75, 0.78, 0.8)
    h = y1 - y0
    w = x1 - x0
    t = cv.dl if night else cv.dp
    fill = cv.c8(col) if night else cv.c8(col, 1)
    # odometer + clock + outside temperature
    dh = h * rng.uniform(0.09, 0.14)
    _seg_digits(cv, x0 + w * 0.1, y1 - h * 0.22, dh, f"{int(rng.integers(0, 999999)):6d}", col, night)
    t.text(((x0 + w * 0.08) * s, (y1 - h * 0.25) * s), ["ODO", "TRIP A", "km", "mi"][int(rng.integers(0, 4))],
           font=_font(dh * s * 0.55), fill=fill, anchor="lb")
    if rng.random() < 0.7:
        _seg_digits(cv, x0 + w * 0.1, y0 + h * 0.12, dh, f"{int(rng.integers(0, 24)):2d}:{int(rng.integers(0, 60)):02d}",
                    col, night)
    if rng.random() < 0.7 and w > h * 1.2:
        t.text(((x1 - w * 0.08) * s, (y0 + h * 0.12) * s), f"{int(rng.integers(-9, 35))}°C",
               font=_font(dh * s * 1.1), fill=fill, anchor="ra")
    # a strip of tell-tales along the LCD's top or bottom edge
    cell = h * rng.uniform(0.16, 0.24)
    strips.append(Strip(x0 + w * 0.12, y0 + h * 0.5, x1 - w * 0.12, y0 + h * 0.5, cell, "lcd"))
    extra.setdefault("lcd", []).append((x0, y0, x1, y1))


def _analogue(rng, W, H, night, cv, strips, extra):
    cw = W * float(np.exp(rng.uniform(np.log(0.9), np.log(2.6))))  # whole cluster .. close-up
    ch = min(H * 1.1, cw * rng.uniform(0.32, 0.5))
    cx0 = W / 2 - cw / 2 + rng.uniform(-0.15, 0.15) * W
    cy0 = H / 2 - ch / 2 + rng.uniform(-0.2, 0.2) * H
    face = rng.uniform(0.004, 0.025) if night else rng.uniform(0.03, 0.12)
    s = SS
    cv.dp.rounded_rectangle([cx0 * s, cy0 * s, (cx0 + cw) * s, (cy0 + ch) * s], radius=ch * s * 0.25,
                            fill=cv.c8((face * 0.8,) * 3, 1))
    mark = BACKLIGHTS[["white", "white", "orange", "red", "ice", "amber"][int(rng.integers(0, 6))]]
    if not night:
        mark = (rng.uniform(0.6, 0.85),) * 3
    needle = BACKLIGHTS[["orange", "red", "orange", "white"][int(rng.integers(0, 4))]]
    if not night:
        needle = (0.85, 0.2, 0.08)
    n = int(rng.choice([2, 2, 2, 1, 3, 4]))
    R = ch * rng.uniform(0.38, 0.47)
    if n == 1:
        centres = [(cx0 + cw * 0.5, cy0 + ch * 0.5, R * 1.1)]
    elif n == 2:
        gap = cw * rng.uniform(0.18, 0.32)
        centres = [(cx0 + cw / 2 - gap / 2 - R, cy0 + ch * 0.5, R), (cx0 + cw / 2 + gap / 2 + R, cy0 + ch * 0.5, R)]
    elif n == 3:
        R = min(R, cw * 0.16)
        centres = [(cx0 + cw * 0.2, cy0 + ch * 0.55, R * 0.8), (cx0 + cw * 0.5, cy0 + ch * 0.5, R * 1.05),
                   (cx0 + cw * 0.8, cy0 + ch * 0.55, R * 0.8)]
    else:
        R = min(R, cw * 0.15)
        centres = [(cx0 + cw * 0.12, cy0 + ch * 0.55, R * 0.5), (cx0 + cw * 0.33, cy0 + ch * 0.5, R),
                   (cx0 + cw * 0.67, cy0 + ch * 0.5, R), (cx0 + cw * 0.88, cy0 + ch * 0.55, R * 0.5)]
    face_c = (face,) * 3
    for i, (x, y, r) in enumerate(centres):
        small = r < R * 0.7
        info = _draw_dial(cv, rng, x, y, r, night, mark, face_c, needle, True, small=small)
        extra.setdefault("dials", []).append((x, y, r))
        if not small and rng.random() < 0.6:
            cell = r * rng.uniform(0.17, 0.26)
            strips.append(Strip(x - r * 0.45, y + r * 0.55, x + r * 0.45, y + r * 0.55, cell, "dial"))
        if not small and rng.random() < 0.3:
            cell = r * rng.uniform(0.15, 0.22)
            strips.append(Strip(x - r * 0.3, y - r * 0.45, x + r * 0.3, y - r * 0.45, cell, "dial"))
    big = [c for c in centres if c[2] >= R * 0.7]
    if len(big) >= 2:
        a, b = big[0], big[1]
        gx0, gx1 = a[0] + a[2] * 1.08, b[0] - b[2] * 1.08
        if gx1 - gx0 > ch * 0.15:
            if rng.random() < 0.55:
                _lcd(cv, rng, gx0 + (gx1 - gx0) * 0.08, cy0 + ch * 0.32, gx1 - (gx1 - gx0) * 0.08, cy0 + ch * 0.85,
                     night, strips, extra)
                strips.append(Strip(gx0, cy0 + ch * 0.18, gx1, cy0 + ch * 0.18, ch * rng.uniform(0.09, 0.14), "gap"))
            else:
                cell = min(gx1 - gx0, ch) * rng.uniform(0.2, 0.32)
                for yy in (0.25, 0.5, 0.75):
                    if rng.random() < 0.7:
                        strips.append(Strip(gx0, cy0 + ch * yy, gx1, cy0 + ch * yy, cell, "gap"))
    elif len(big) == 1 and rng.random() < 0.7:
        x, y, r = big[0]
        _lcd(cv, rng, x - r * 0.45, y + r * 0.15, x + r * 0.45, y + r * 0.75, night, strips, extra)
    # bars along the top and bottom of the cluster
    for yy in (0.06, 0.94):
        if rng.random() < 0.6:
            strips.append(Strip(cx0 + cw * 0.15, cy0 + ch * yy, cx0 + cw * 0.85, cy0 + ch * yy,
                                ch * rng.uniform(0.07, 0.12), "bar"))
    return face


def _digital(rng, W, H, night, cv, strips, extra):
    s = SS
    cw = W * float(np.exp(rng.uniform(np.log(0.95), np.log(2.4))))
    ch = min(H * 1.05, cw * rng.uniform(0.36, 0.55))
    x0 = W / 2 - cw / 2 + rng.uniform(-0.1, 0.1) * W
    y0 = H / 2 - ch / 2 + rng.uniform(-0.15, 0.15) * H
    face = rng.uniform(0.01, 0.04) if night else rng.uniform(0.04, 0.1)
    tint = np.array([0.7, 0.85, 1.2]) if rng.random() < 0.6 else np.array([1, 1, 1])
    cv.dp.rounded_rectangle([x0 * s, y0 * s, (x0 + cw) * s, (y0 + ch) * s], radius=ch * s * 0.06,
                            fill=cv.c8(np.clip(face * tint, 0, 1), 1))
    accent = BACKLIGHTS[["ice", "white", "orange", "red", "ice"][int(rng.integers(0, 5))]]
    dim = tuple(c * 0.35 for c in accent)
    for k, cxr in enumerate((0.25, 0.75)):
        r = ch * rng.uniform(0.32, 0.42)
        X, Y = (x0 + cw * cxr) * s, (y0 + ch * 0.52) * s
        wd = max(3, int(r * s * rng.uniform(0.04, 0.09)))
        box = [X - r * s, Y - r * s, X + r * s, Y + r * s]
        cv.dl.arc(box, 135, 405, fill=cv.c8(dim), width=wd)
        fill_to = 135 + 270 * rng.uniform(0.0, 0.5)
        cv.dl.arc(box, 135, fill_to, fill=cv.c8(accent), width=wd)
        for i in range(0, 9):
            a = math.radians(225 - 270 * i / 8)
            tx, ty = X + r * s * 0.72 * math.cos(a), Y - r * s * 0.72 * math.sin(a)
            cv.dl.text((tx, ty), str(i * (20 if k == 0 else 1)), font=_font(r * s * 0.1),
                       fill=cv.c8(BACKLIGHTS["white"]), anchor="mm")
        if k == 0:
            cv.dl.text((X, Y), str(int(rng.choice([0, 0, 30, 50, 88]))), font=_font(r * s * 0.45),
                       fill=cv.c8(BACKLIGHTS["white"]), anchor="mm")
            cv.dl.text((X, Y + r * s * 0.35), "km/h", font=_font(r * s * 0.12), fill=cv.c8(dim), anchor="mm")
        extra.setdefault("dials", []).append((x0 + cw * cxr, y0 + ch * 0.52, r))
    _lcd(cv, rng, x0 + cw * 0.4, y0 + ch * 0.3, x0 + cw * 0.6, y0 + ch * 0.8, True, strips, extra)
    for yy in (0.08, 0.92):
        strips.append(Strip(x0 + cw * 0.1, y0 + ch * yy, x0 + cw * 0.9, y0 + ch * yy, ch * rng.uniform(0.07, 0.11), "bar"))
    return face


def procedural(rng, W: int, H: int, night: bool | None = None, kind: str | None = None) -> Scene:
    if night is None:
        night = bool(rng.random() < 0.6)
    kind = kind or ["analogue", "analogue", "analogue", "digital"][int(rng.integers(0, 4))]
    img = _plastic(rng, H, W, rng.uniform(0.01, 0.04) if night else rng.uniform(0.05, 0.16))
    cv = _Canvas(W, H)
    strips: list[Strip] = []
    extra: dict = {}
    face = (_digital if kind == "digital" else _analogue)(rng, W, H, night, cv, strips, extra)
    plate, light = cv.finish()
    _over(img, plate)
    if night:
        img += light * rng.uniform(0.75, 1.0)
        img += _blur(light, max(1.0, 0.004 * W * rng.uniform(1, 3))) * rng.uniform(0.25, 0.6)
    img = np.clip(img, 0, 1).astype(np.float32)
    return Scene(img, strips, night, face, kind)


# ---------------- photos ----------------

def photo_list(art_dir: Path) -> list[dict]:
    """Rows of ART_LICENCES.csv whose file is a background photo (photos/...)."""
    p = Path(art_dir) / "ART_LICENCES.csv"
    if not p.exists():
        return []
    return [r for r in csv.DictReader(p.open(encoding="utf-8")) if r["file"].startswith("photos/")]


@lru_cache(maxsize=16)
def _load_photo(path: str) -> np.ndarray:
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((1280, 1280))
        a = np.asarray(im, dtype=np.float32) / 255.0
    a.setflags(write=False)
    return a


def photo(rng, W: int, H: int, path: str, licence: str, attribution: str, avoid=()) -> Scene | None:
    """A random crop of a cluster photo, rows placed on its dark, flat areas. Crops never
    include an `avoid` area (normalised x0, y0, x1, y1). None if no crop fits."""
    import cv2

    src = _load_photo(path)
    sh, sw = src.shape[:2]
    for _ in range(20):
        k = max(W / sw, H / sh) * rng.uniform(1.0, 1.8)
        cw, chh = int(W / k), int(H / k)
        x = int(rng.integers(0, max(1, sw - cw + 1)))
        y = int(rng.integers(0, max(1, sh - chh + 1)))
        if not any(
                x < x1 * sw and x0 * sw < x + cw and y < y1 * sh and y0 * sh < y + chh for x0, y0, x1, y1 in avoid):
            break
    else:
        return None
    img = cv2.resize(src[y : y + chh, x : x + cw], (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
    lum = img.mean(-1)
    night = float(np.median(lum)) < 0.12
    strips = []
    cell = W * rng.uniform(0.035, 0.07)
    # dark, flat bands where a row of tell-tales could sit
    loc = _blur(lum, cell * 0.6)
    var = _blur((lum - loc) ** 2, cell * 0.6)
    ok = (loc < np.percentile(loc, 45)) & (var < 0.004)
    for _ in range(12):
        yy = float(rng.uniform(cell, H - cell))
        row = ok[int(yy)]
        xs = np.nonzero(row)[0]
        if len(xs) < cell * 3:
            continue
        x0 = float(xs[int(rng.integers(0, len(xs)))])
        run = x0
        while run + 1 < W and row[int(run + 1)]:
            run += 1
        if run - x0 >= cell * 2.5:
            strips.append(Strip(x0, yy, run, yy, cell, "photo"))
    return Scene(img, strips, night, float(np.median(lum)), "photo", licence, attribution)
