"""Synthetic dashboard composites: lit symbols in tell-tale rows on a cluster
background, plus unlabelled hard negatives and occluders.

compose() builds one image in memory; generate() streams N of them to a dataset
folder (train only), seeded per image so the same seed gives identical bytes.

Labels: one box per lit symbol, tight around its shape (not its glow). Never
labelled: unlit grey "ghosts" of any class, gear letters, menu icons and text
(real dashboard symbols that are not classes, see art/index.yaml), and dim,
blurred, upside-down reflections of lit symbols in the cluster glass. Turn
arrows are a class here (turn_signal), so they never appear as lit negatives.
A symbol that an occluder leaves less than 60% visible loses its box.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .backgrounds import Scene, Strip, _blur, _font, photo, procedural
from .intake import Sample
from .lit import add_light, colour_rgb, light, margin_for
from .symbols import ART_DIR, mask, negative_art, to_rgba, variants

SIZES = [(640, 480), (800, 600), (960, 720), (720, 540), (960, 540), (800, 450), (640, 640), (480, 640), (600, 800)]
MIN_W, MAX_W = 0.02, 0.12  # box width as a fraction of image width
MIN_VISIBLE = 0.6
LIT_NEG_COLOURS = ("white", "amber", "green", "blue", "red")
# Round 4: with this probability (env WL_ANY_COLOUR, default 0 = the class's own colours) a lit symbol is drawn
# in any lit colour, so the detector has to read the shape. The app asks the user the colour and uses the
# catalog's colours to pick among the detector's shape candidates; a detector that reads "reddish glow" as
# "a red class" told users an amber check-engine lamp was the charging light.
ANY_COLOUR_P = float(os.environ.get("WL_ANY_COLOUR", "0"))


def pick_colour(rng, sym) -> str:
    if ANY_COLOUR_P and rng.random() < ANY_COLOUR_P:
        return LIT_NEG_COLOURS[int(rng.integers(0, len(LIT_NEG_COLOURS)))]
    return sym.colours[int(rng.integers(0, len(sym.colours)))]


@dataclass
class SynthSample(Sample):
    image: Any = None
    meta: dict = field(default_factory=dict)


@lru_cache(maxsize=1)
def _licences() -> dict:
    rows = csv.DictReader((ART_DIR / "ART_LICENCES.csv").open(encoding="utf-8"))
    return {r["file"]: r for r in rows}


def _licence_of(files: set, scene: Scene) -> tuple[str, str]:
    lic = _licences()
    parts, kinds = [], set()
    for f in sorted(files):
        r = lic.get(f)
        if r is None:
            raise ValueError(f"{f} is not in ART_LICENCES.csv")
        if r["licence"].startswith("CC BY"):
            kinds.add("SA" if "SA" in r["licence"] else "BY")
            parts.append(r["attribution"])
    if scene.kind == "photo":
        kinds.add("SA" if "SA" in scene.licence else ("BY" if "BY" in scene.licence else ""))
        parts.append(scene.attribution)
    licence = "CC BY-SA 4.0" if "SA" in kinds else ("CC BY 4.0" if "BY" in kinds else "CC0")
    head = "Synthetic composite by Wrenchy (procedural background, own work)" if scene.kind != "photo" else \
        "Synthetic composite by Wrenchy on a photo"
    return licence, "; ".join([head] + parts)


# ---------------- slots ----------------

class _Busy:
    """Where the background already has detail (numerals, ticks, needles, LCD text): a cell
    there is not used, so a tell-tale never sits on top of a needle or a numeral."""

    def __init__(self, img, W):
        lum = img.max(-1)
        hp = np.abs(lum - _blur(lum, max(2.0, 0.015 * W)))
        b = (hp > 0.1).astype(np.float64)
        self.ii = np.pad(b.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        self.H, self.W = b.shape

    def frac(self, x0, y0, x1, y1) -> float:
        x0, y0 = int(max(0, x0)), int(max(0, y0))
        x1, y1 = int(min(self.W, x1)), int(min(self.H, y1))
        if x1 <= x0 or y1 <= y0:
            return 1.0
        ii = self.ii
        return float(ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]) / ((x1 - x0) * (y1 - y0))

    def clear(self, cx, cy, cell) -> bool:
        h = cell * 0.62
        return self.frac(cx - h, cy - h, cx + h, cy + h) < 0.008


def _slots(scene: Scene, rng, W, H, need: int, busy: "_Busy") -> list[list[tuple]]:
    """Cells (cx, cy, cell) grouped by strip, strips in random order. Adds plain rows
    when the background offers too few."""
    lo, hi = 0.028 * W, 0.11 * W
    strips = list(scene.strips)
    order = rng.permutation(len(strips)) if strips else []
    groups = []
    for i in order:
        g = [c for c in _cells(strips[i], rng, W, H, lo, hi) if busy.clear(*c)]
        if g:
            groups.append(g)
    tries = 0
    while sum(len(g) for g in groups) < need and tries < 50:
        tries += 1
        cell = float(np.exp(rng.uniform(np.log(lo), np.log(hi * 0.8))))
        y = float(rng.uniform(cell, H - cell))
        x0 = float(rng.uniform(cell, W * 0.5))
        x1 = float(min(W - cell, x0 + rng.uniform(3, 8) * cell * 1.5))
        g = [c for c in _cells(Strip(x0, y, x1, y, cell, "extra"), rng, W, H, lo, hi) if busy.clear(*c)]
        if g and not any(_near(g[0], h) for gg in groups for h in gg):
            groups.append(g)
    return groups


def _near(a, b) -> bool:
    return abs(a[0] - b[0]) < (a[2] + b[2]) * 0.7 and abs(a[1] - b[1]) < (a[2] + b[2]) * 0.7


def _cells(s: Strip, rng, W, H, lo, hi):
    cell = float(np.clip(s.cell, lo, hi))
    L = math.hypot(s.x1 - s.x0, s.y1 - s.y0)
    pitch = cell * rng.uniform(1.25, 1.8)
    n = max(1, int(L / pitch) + 1)
    out = []
    for k in range(n):
        t = 0.5 if n == 1 else k / (n - 1)
        cx, cy = s.x0 + (s.x1 - s.x0) * t, s.y0 + (s.y1 - s.y0) * t
        m = cell * 0.65
        if m <= cx <= W - m and m <= cy <= H - m:
            out.append((cx, cy, cell))
    return out


# ---------------- drawing helpers ----------------

def _paint(img, m, x, y, colour, alpha=1.0):
    """Opaque paint (unlit print, occluder) of mask m at top-left (x, y)."""
    H, W = img.shape[:2]
    h, w = m.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    a = (m[y0 - y : y1 - y, x0 - x : x1 - x] * alpha)[..., None]
    reg = img[y0:y1, x0:x1]
    reg *= 1 - a
    reg += np.asarray(colour, np.float32)[None, None, :] * a


def _text_mask(text: str, height: float) -> np.ndarray:
    f = _font(height * 2.6)
    l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 4, b - t + 4))
    ImageDraw.Draw(im).text((2 - l, 2 - t), text, font=f, fill=255)
    a = np.asarray(im, np.float32) / 255.0
    ys, xs = np.nonzero(a > 0.05)
    a = a[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    k = height / a.shape[0]
    import cv2

    return cv2.resize(a, (max(1, round(a.shape[1] * k)), max(1, round(height))), interpolation=cv2.INTER_AREA)


def _overlaps(r, rects, pad=0.0) -> bool:
    x, y, w, h = r
    for a, b, c, d in rects:
        if x < a + c + pad and a < x + w + pad and y < b + d + pad and b < y + h + pad:
            return True
    return False


def _lit_params(rng, s, night):
    if night:
        return dict(glow_radius=s * rng.uniform(0.05, 0.16), glow_gain=rng.uniform(0.35, 0.9),
                    intensity=rng.uniform(0.85, 1.0))
    return dict(glow_radius=s * rng.uniform(0.03, 0.08), glow_gain=rng.uniform(0.12, 0.35),
                intensity=rng.uniform(0.75, 1.0))


# ---------------- occluders ----------------

def _occluder(rng, W, H, kind, night=False):
    """(alpha HxW, colour HxWx3, additive?) for one occluder."""
    import cv2

    a = np.zeros((H, W), np.float32)
    col = np.zeros((H, W, 3), np.float32)
    if kind == "rim":
        R = rng.uniform(0.8, 1.6) * max(W, H)
        cx = rng.uniform(-0.2, 1.2) * W
        cy = H + R * rng.uniform(0.55, 0.95)
        th = int(rng.uniform(0.05, 0.12) * H)
        cv2.circle(a, (int(cx), int(cy)), int(R), 1.0, th, cv2.LINE_AA)
        shade = rng.uniform(0.02, 0.09)
        col[:] = shade
        hl = np.zeros_like(a)
        cv2.circle(hl, (int(cx), int(cy)), int(R + th * 0.25), 1.0, max(1, th // 6), cv2.LINE_AA)
        col += (_blur(hl, max(1.0, th * 0.08)) * rng.uniform(0.05, 0.25))[..., None]
        add = False
    elif kind == "spoke":
        x = rng.uniform(0.1, 0.9) * W
        ang = rng.uniform(-0.6, 0.6)
        th = rng.uniform(0.05, 0.12) * W
        p0 = (x, H + th)
        p1 = (x + math.sin(ang) * H * rng.uniform(0.35, 0.6), H - math.cos(ang) * H * rng.uniform(0.35, 0.6))
        cv2.line(a, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), 1.0, int(th), cv2.LINE_AA)
        col[:] = rng.uniform(0.02, 0.1)
        add = False
    elif kind == "hand":
        skin = np.array([rng.uniform(0.35, 0.85), 0, 0], np.float32)
        skin[1] = skin[0] * rng.uniform(0.62, 0.75)
        skin[2] = skin[0] * rng.uniform(0.48, 0.62)
        skin *= rng.uniform(0.05, 0.2) if night else rng.uniform(0.2, 0.6)
        cx, cy = rng.uniform(0, 1) * W, H * rng.uniform(0.85, 1.15)
        r = rng.uniform(0.08, 0.16) * W
        cv2.ellipse(a, (int(cx), int(cy)), (int(r), int(r * 1.3)), rng.uniform(-30, 30), 0, 360, 1.0, -1, cv2.LINE_AA)
        for k in range(int(rng.integers(2, 5))):
            ang = math.radians(rng.uniform(60, 120))
            L = r * rng.uniform(1.2, 2.0)
            fx = cx + (k - 1.5) * r * 0.45
            cv2.line(a, (int(fx), int(cy - r)), (int(fx + math.cos(ang) * L), int(cy - r - math.sin(ang) * L)), 1.0,
                     int(r * 0.38), cv2.LINE_AA)
        a = _blur(a, max(1.0, r * 0.03))
        shade = 0.7 + 0.6 * np.linspace(0, 1, W, dtype=np.float32)[None, :]
        col[:] = skin
        col *= shade[..., None]
        add = False
    else:  # glare streak on the glass
        ang = rng.uniform(-1.2, 1.2)
        th = rng.uniform(0.03, 0.12) * W
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        L = max(W, H)
        cv2.line(a, (int(cx - math.cos(ang) * L), int(cy - math.sin(ang) * L)),
                 (int(cx + math.cos(ang) * L), int(cy + math.sin(ang) * L)), 1.0, int(th), cv2.LINE_AA)
        a = _blur(a, th * 0.35) * rng.uniform(0.2, 0.45)
        col[:] = np.array([1.0, 1.0, 1.0]) * rng.uniform(0.8, 1.0)
        add = True
    return np.clip(a, 0, 1), col, add


def _coverage(m, x, y, a):
    h, w = m.shape
    return float((m * a[y : y + h, x : x + w]).sum() / max(m.sum(), 1e-6))


def _forced_band(m, x, y, cover, side, W, H):
    """Alpha for an opaque band over `cover` of the symbol's ink, entering from `side`."""
    a = np.zeros((H, W), np.float32)
    h, w = m.shape
    if cover <= 0:
        return a
    total = m.sum()
    prof = m.sum(0) if side in ("left", "right") else m.sum(1)
    if side in ("right", "bottom"):
        prof = prof[::-1]
    cum = np.cumsum(prof) / total
    k = int(np.searchsorted(cum, cover, side="right"))  # whole lines with cum <= cover
    covered = cum[k - 1] if k > 0 else 0.0
    rest = (cover - covered) / (prof[k] / total) if k < len(prof) and prof[k] > 0 else 0.0
    line = np.zeros(len(prof), np.float32)
    line[:k] = 1.0
    if k < len(line):
        line[k] = np.clip(rest, 0, 1)
    if side in ("right", "bottom"):
        line = line[::-1]
    if side in ("left", "right"):
        a[y : y + h, x : x + w] = line[None, :]
    else:
        a[y : y + h, x : x + w] = line[:, None]
    return a


# ---------------- compose ----------------

def _pick_classes(rng, catalog, n, weights):
    p = np.ones(len(catalog)) if weights is None else np.asarray(weights, float)
    p = p / p.sum()
    replace = n > len(catalog)
    return [int(c) for c in rng.choice(len(catalog), size=n, replace=replace, p=p)]


def _tile(rng, m: np.ndarray):
    """Backlit-tile shape for symbol mask m: a rounded rectangle 1.25-1.9x the symbol with the symbol
    darkened inside it. Returns (tile mask, x offset, y offset of the symbol in the tile)."""
    import cv2

    h, w = m.shape
    th, tw = int(round(h * rng.uniform(1.25, 1.7))), int(round(w * rng.uniform(1.3, 1.9)))
    oy, ox = (th - h) // 2 + int(rng.integers(-1, 2)), (tw - w) // 2 + int(rng.integers(-1, 2))
    oy, ox = int(np.clip(oy, 0, th - h)), int(np.clip(ox, 0, tw - w))
    t = np.zeros((th, tw), np.uint8)
    r = int(min(th, tw) * rng.uniform(0.0, 0.3))
    cv2.rectangle(t, (r, 0), (tw - 1 - r, th - 1), 255, -1)
    cv2.rectangle(t, (0, r), (tw - 1, th - 1 - r), 255, -1)
    for cx, cy in ((r, r), (tw - 1 - r, r), (r, th - 1 - r), (tw - 1 - r, th - 1 - r)):
        cv2.circle(t, (cx, cy), r, 255, -1)
    t = t.astype(np.float32) / 255.0
    t[oy:oy + h, ox:ox + w] *= 1.0 - m * float(rng.uniform(0.55, 0.95))
    return t, ox, oy


def closeup(rng, catalog, class_weights=None) -> SynthSample:
    """One symbol filling 35-90% of a plain frame: an icon photographed or rendered up close (flat paint on a
    solid or gradient ground, or lit with glow on a dark one). Covers the full-frame icon images the
    clustered composites never produce."""
    W, H = SIZES[int(rng.integers(0, len(SIZES)))]
    ci = _pick_classes(rng, catalog, 1, class_weights)[0]
    sym = catalog[ci]
    vs = variants(sym.id)
    vi = int(rng.integers(0, len(vs)))
    v = vs[vi]
    mirrored = bool(sym.flip_safe and rng.random() < 0.5)
    s = int(min(W, H) * rng.uniform(0.35, 0.9))
    m = mask(v["file"], v["style"], max(8, s), float(rng.uniform(0.92, 1.08)), mirrored)
    h, w = m.shape
    if w > W - 2 or h > H - 2:
        k = min((W - 2) / w, (H - 2) / h)
        m = mask(v["file"], v["style"], max(8, int(s * k)), 1.0, mirrored)
        h, w = m.shape
    x = int(rng.integers(1, max(2, W - w - 1)))
    y = int(rng.integers(1, max(2, H - h - 1)))
    colour = pick_colour(rng, sym)
    flat = rng.random() < 0.5
    if flat:
        g0 = rng.uniform(0.0, 0.55, 3).astype(np.float32) * (1.0 if rng.random() < 0.5 else rng.uniform(0.1, 0.4))
        g1 = np.clip(g0 + rng.uniform(-0.12, 0.12, 3), 0, 1).astype(np.float32)
        ramp = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        img = (g0 * (1 - ramp) + g1 * ramp) * np.ones((H, W, 3), np.float32)
        _paint(img, m, x, y, colour_rgb(colour, 4.0, rng))
    else:
        img = np.full((H, W, 3), rng.uniform(0.0, 0.12), np.float32)
        lp = _lit_params(rng, max(h, w), True)
        lim = light(to_rgba(m), colour, lp["glow_radius"] * 0.5, float(rng.uniform(0.6, 0.95)), rng=rng,
                    glow_gain=lp["glow_gain"], fringe=float(rng.uniform(0.3, 1.2)), intensity=lp["intensity"])
        p = margin_for(lp["glow_radius"] * 0.5)
        add_light(img, lim, x - p, y - p)
    img[:] = _blur(img, rng.uniform(0.3, 1.2) * W / 800)
    img += rng.normal(0, rng.uniform(0.003, 0.015), (H, W, 1)).astype(np.float32)
    out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    licence, attribution = _licence_of({v["file"]}, Scene(img, [], False, 0.0, "closeup", "", ""))
    meta = dict(lit=[dict(cls=ci, colour=colour, variant=vi, mirrored=mirrored, box=(x / W, y / H, w / W, h / H))],
                negatives=[], occluders=[], background="closeup", night=not flat, size=(W, H))
    return SynthSample(image_path="", boxes=[(ci, x / W, y / H, w / W, h / H)], source="synthetic", licence=licence,
                       attribution=attribution, group_key="", image=out, meta=meta)


def compose(rng, catalog, n_symbols: int, *, size=None, force_negatives: bool = False, force_occlusion=None,
            photos=(), photo_prob: float = 0.3, class_weights=None, tile_prob: float = 0.0) -> SynthSample:
    """One synthetic image with n_symbols lit (labelled) symbols. force_negatives: at least one
    ghost, gear strip, menu icon and reflection. force_occlusion=f: every lit symbol gets an
    opaque band over fraction f of its ink (boxes < 60% visible are dropped)."""
    if not 1 <= n_symbols <= 8:
        raise ValueError("n_symbols must be 1-8")
    W, H = size or SIZES[int(rng.integers(0, len(SIZES)))]
    scene = None
    if photos and rng.random() < photo_prob:
        ph = photos[int(rng.integers(0, len(photos)))]
        scene = photo(rng, W, H, ph["path"], ph["licence"], ph["attribution"], ph.get("avoid", ()))
    if scene is None:
        scene = procedural(rng, W, H)
    img = scene.image
    night = scene.night
    busy = _Busy(img, W)
    groups = _slots(scene, rng, W, H, need=n_symbols + 6, busy=busy)
    flat = [c for g in groups for c in g]
    # lit symbols take cells from the first strips (rows of lights, like a real cluster)
    pool = min(len(flat), max(n_symbols, int(math.ceil(n_symbols * rng.uniform(1.0, 1.8)))))
    lit_idx = sorted(int(i) for i in rng.choice(pool, size=min(n_symbols, pool), replace=False))
    used_groups = set()
    gi = 0
    for g_no, g in enumerate(groups):
        for _ in g:
            if gi < pool:
                used_groups.add(g_no)
            gi += 1
    classes = _pick_classes(rng, catalog, n_symbols, class_weights)
    files: set = set()
    lit, rects = [], []
    for k, ci in enumerate(lit_idx):
        cx, cy, cell = flat[ci]
        sym = catalog[classes[k]]
        vs = variants(sym.id)
        vi = int(rng.integers(0, len(vs)))
        v = vs[vi]
        mirrored = bool(sym.flip_safe and rng.random() < 0.5)
        aspect = float(rng.uniform(0.92, 1.08))
        s = cell * rng.uniform(0.72, 0.95)
        m = mask(v["file"], v["style"], max(6, int(round(s))), aspect, mirrored)
        wf = m.shape[1] / W
        if not MIN_W <= wf <= MAX_W:
            target = float(np.clip(wf, MIN_W * 1.12, MAX_W * 0.95)) * W
            s = s * target / m.shape[1]
            m = mask(v["file"], v["style"], max(6, int(round(s))), aspect, mirrored)
        h, w = m.shape
        x = int(round(np.clip(cx - w / 2 + rng.uniform(-0.05, 0.05) * cell, 1, W - w - 1)))
        y = int(round(np.clip(cy - h / 2 + rng.uniform(-0.05, 0.05) * cell, 1, H - h - 1)))
        colour = pick_colour(rng, sym)
        lp = _lit_params(rng, max(h, w), night)
        if tile_prob and rng.random() < tile_prob:
            # backlit tile (1990s-2000s clusters): the whole rounded tile glows and the symbol is a darker
            # cut-out in it. The box stays on the symbol, as the test labels draw it.
            t, ox, oy = _tile(rng, m)
            lim = light(to_rgba(t), colour, lp["glow_radius"], float(rng.uniform(0.6, 0.95)), rng=rng,
                        glow_gain=lp["glow_gain"], fringe=float(rng.uniform(0.3, 1.2)), intensity=lp["intensity"])
            p = margin_for(lp["glow_radius"])
            add_light(img, lim, x - ox - p, y - oy - p)
        else:
            lim = light(to_rgba(m), colour, lp["glow_radius"], float(rng.uniform(0.6, 0.95)), rng=rng,
                        glow_gain=lp["glow_gain"], fringe=float(rng.uniform(0.3, 1.2)), intensity=lp["intensity"])
            p = margin_for(lp["glow_radius"])
            add_light(img, lim, x - p, y - p)
        files.add(v["file"])
        lit.append(dict(cls=classes[k], colour=colour, variant=vi, mirrored=mirrored, m=m, x=x, y=y,
                        box=(x / W, y / H, w / W, h / H), visible=1.0, s=max(h, w), lp=lp))
        rects.append((x, y, w, h))

    negatives = []
    neg_rects = []
    free = [c for i, c in enumerate(flat) if i not in set(lit_idx)]
    # ghosts: unlit grey prints in the unused cells of the rows in use
    p_ghost = 0.25 if night else 0.55
    ghosts_cells = [c for i, c in enumerate(flat) if i not in set(lit_idx) and i < pool + 4 and rng.random() < p_ghost]
    if force_negatives and not ghosts_cells and free:
        ghosts_cells = [free[0]]
    for cx, cy, cell in ghosts_cells:
        cls = int(rng.integers(0, len(catalog)))
        vs = variants(catalog[cls].id)
        v = vs[int(rng.integers(0, len(vs)))]
        m = mask(v["file"], v["style"], max(6, int(cell * rng.uniform(0.72, 0.95))))
        h, w = m.shape
        x, y = int(cx - w / 2), int(cy - h / 2)
        if _overlaps((x, y, w, h), rects + neg_rects, pad=2) or x < 0 or y < 0 or x + w > W or y + h > H:
            continue
        g = float(np.clip(scene.face + (rng.uniform(0.03, 0.12) if not night else rng.uniform(0.012, 0.045)), 0, 1))
        _paint(img, m, x, y, (g, g, g), alpha=float(rng.uniform(0.7, 1.0)))
        files.add(v["file"])
        negatives.append(dict(kind="ghost", grey=True, cls=cls, box=(x / W, y / H, w / W, h / H)))
        neg_rects.append((x, y, w, h))

    def free_spot(w, h):
        cand = [c for c in free if not _overlaps((int(c[0] - w / 2), int(c[1] - h / 2), w, h), rects + neg_rects, 3)]
        for _ in range(40):
            if cand and rng.random() < 0.6:
                cx, cy, _c = cand[int(rng.integers(0, len(cand)))]
                x, y = int(cx - w / 2), int(cy - h / 2)
            else:
                x, y = int(rng.uniform(2, max(3, W - w - 2))), int(rng.uniform(2, max(3, H - h - 2)))
            if 0 <= x and 0 <= y and x + w <= W and y + h <= H and not _overlaps((x, y, w, h), rects + neg_rects, 3) \
                    and busy.frac(x, y, x + w, y + h) < 0.015:
                return x, y
        return None

    base_cell = float(np.median([c[2] for c in flat])) if flat else 0.05 * W

    # gear letters P R N D (one lit), as in an LCD or a shifter readout
    if force_negatives or rng.random() < 0.25:
        letters = ["P", "R", "N", "D"] + (["S"] if rng.random() < 0.3 else [])
        hgt = base_cell * rng.uniform(0.4, 0.7)
        ms = [_text_mask(t, hgt) for t in letters]
        gap = int(hgt * rng.uniform(0.35, 0.7))
        tw = sum(m.shape[1] for m in ms) + gap * (len(ms) - 1)
        spot = free_spot(tw, ms[0].shape[0])
        if spot:
            x, y = spot
            on = int(rng.integers(0, len(ms)))
            col = LIT_NEG_COLOURS[int(rng.integers(0, len(LIT_NEG_COLOURS)))]
            for i, m in enumerate(ms):
                if i == on:
                    lp = _lit_params(rng, hgt, night)
                    lim = light(to_rgba(m), col, lp["glow_radius"], float(rng.uniform(0.6, 0.95)), rng=rng,
                                glow_gain=lp["glow_gain"])
                    add_light(img, lim, x - margin_for(lp["glow_radius"]), y - margin_for(lp["glow_radius"]))
                else:
                    add_light(img, to_rgba(m * rng.uniform(0.25, 0.5)), x, y, gain=0.6)
                x += m.shape[1] + gap
            negatives.append(dict(kind="gear", grey=False, cls=None, box=(spot[0] / W, spot[1] / H, tw / W, ms[0].shape[0] / H)))
            neg_rects.append((spot[0], spot[1], tw, ms[0].shape[0]))

    # menu icons and readout text, lit (includes text lamps and glowing digits as hard negatives)
    n_menu = 1 if force_negatives else 0
    if rng.random() < 0.55:
        n_menu = max(n_menu, int(rng.integers(1, 5)))
    neg_art = negative_art()
    neg_texts = [
        "km/h", "°C", "TRIP", "12:34", "ODO", "AVG", "mi", "D3", "L/100km", "RANGE",
        "CHECK", "BRAKE", "ABS", "SRS", "EPC", "VSC", "TRC", "OIL", "TEMP", "SERVICE",
        "8", "0", "88:88", "88888", "12345", "68°F",
    ]
    for _ in range(n_menu):
        if rng.random() < 0.45:
            f = neg_art[int(rng.integers(0, len(neg_art)))]
            m = mask(f, "plain", max(6, int(base_cell * rng.uniform(0.6, 0.95))))
            files.add(f)
        else:
            t = neg_texts[int(rng.integers(0, len(neg_texts)))]
            m = _text_mask(t, min(base_cell * rng.uniform(0.35, 0.7), 0.045 * H))
        h, w = m.shape
        spot = free_spot(w, h)
        if not spot:
            continue
        col = LIT_NEG_COLOURS[int(rng.integers(0, len(LIT_NEG_COLOURS)))]
        lp = _lit_params(rng, max(h, w), night)
        lim = light(to_rgba(m), col, lp["glow_radius"], float(rng.uniform(0.6, 0.95)), rng=rng, glow_gain=lp["glow_gain"],
                    intensity=lp["intensity"])
        add_light(img, lim, spot[0] - margin_for(lp["glow_radius"]), spot[1] - margin_for(lp["glow_radius"]))
        negatives.append(dict(kind="menu", grey=False, cls=None, box=(spot[0] / W, spot[1] / H, w / W, h / H)))
        neg_rects.append((spot[0], spot[1], w, h))

    # reflection of a lit symbol in the cluster glass: upside down, dim, soft
    if lit and (force_negatives or rng.random() < 0.15):
        for _ in range(10):
            src = lit[int(rng.integers(0, len(lit)))]
            m = src["m"][::-1, :]
            h, w = m.shape
            x = int(src["x"] + rng.uniform(-0.4, 0.4) * w)
            y = int(src["y"] + h * rng.uniform(1.2, 2.2))
            if x < 0 or y < 0 or x + w > W or y + h > H or _overlaps((x, y, w, h), rects + neg_rects, 2):
                continue
            soft = _blur(np.ascontiguousarray(m), max(0.8, 0.06 * max(h, w)))
            c = colour_rgb(src["colour"])
            e = np.dstack([np.broadcast_to(c, soft.shape + (3,)), soft[..., None]])
            add_light(img, Image.fromarray((e * 255).astype(np.uint8), "RGBA"), x, y, gain=float(rng.uniform(0.08, 0.22)))
            negatives.append(dict(kind="reflection", grey=False, cls=src["cls"], box=(x / W, y / H, w / W, h / H)))
            break

    # occluders
    occ_kinds = []
    if force_occlusion is not None:
        for inst in lit:
            side = ["left", "right", "top", "bottom"][int(rng.integers(0, 4))]
            a = _forced_band(inst["m"], inst["x"], inst["y"], float(force_occlusion), side, W, H)
            inst["visible"] = 1.0 - _coverage(inst["m"], inst["x"], inst["y"], a)
            shade = rng.uniform(0.02, 0.08)
            _paint(img, a, 0, 0, (shade, shade, shade))
            occ_kinds.append("band")
    elif rng.random() < 0.3:
        kind = ["rim", "rim", "spoke", "hand", "glare", "glare"][int(rng.integers(0, 6))]
        for _ in range(5):
            a, col, additive = _occluder(rng, W, H, kind, night)
            cov = [_coverage(i["m"], i["x"], i["y"], a) for i in lit]
            if max(cov, default=0.0) <= 0.30:
                for i, c in zip(lit, cov):
                    i["visible"] = 1.0 - c
                if additive:
                    img += col * a[..., None]
                else:
                    img *= 1 - a[..., None]
                    img += col * a[..., None]
                occ_kinds.append(kind)
                break

    # camera: glass sheen by day, vignette, slight softness, sensor noise
    if not night:
        y_ = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        x_ = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        ang = rng.uniform(0, math.pi)
        sheen = np.clip(1 - np.abs(np.cos(ang) * x_ + np.sin(ang) * y_ - rng.uniform(-0.6, 0.6)) / rng.uniform(0.3, 0.9), 0, 1)
        img += (sheen ** 2 * rng.uniform(0.01, 0.07))[..., None]
    yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    img *= (1 - rng.uniform(0.0, 0.35) * (xx ** 2 + yy ** 2) / 2)[..., None]
    img[:] = _blur(img, rng.uniform(0.3, 0.9) * W / 800)
    sigma = rng.uniform(0.006, 0.02) if night else rng.uniform(0.003, 0.01)
    img += rng.normal(0, sigma, (H, W, 1)).astype(np.float32) + rng.normal(0, sigma * 0.4, (H, W, 3)).astype(np.float32)
    out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")

    boxes = []
    for inst in lit:
        inst["kept"] = inst["visible"] >= MIN_VISIBLE - 1e-4  # float32 sums
        if inst["kept"]:
            bx, by, bw, bh = inst["box"]
            bx, by = max(0.0, bx), max(0.0, by)
            boxes.append((inst["cls"], bx, by, min(bw, 1 - bx), min(bh, 1 - by)))
    licence, attribution = _licence_of(files, scene)
    meta = dict(
        lit=[{k: v for k, v in i.items() if k not in ("m", "lp")} for i in lit],
        negatives=negatives, occluders=occ_kinds, background=scene.kind, night=night, size=(W, H),
    )
    return SynthSample(image_path="", boxes=boxes, source="synthetic", licence=licence, attribution=attribution,
                       group_key="", image=out, meta=meta)


# ---------------- dataset ----------------

N_WEIGHTS = np.array([0.08, 0.14, 0.16, 0.16, 0.14, 0.12, 0.10, 0.10])  # P(1..8 lit symbols)


def _one(args):
    i, seed, catalog, photos, class_weights, photo_prob, tile_prob, closeup_prob = args
    rng = np.random.default_rng([int(seed), int(i)])
    n = int(rng.choice(8, p=N_WEIGHTS / N_WEIGHTS.sum())) + 1
    if closeup_prob and rng.random() < closeup_prob:
        smp = closeup(rng, catalog, class_weights)
    else:
        smp = compose(rng, catalog, n, photos=photos, class_weights=class_weights, photo_prob=photo_prob,
                      tile_prob=tile_prob)
    buf = io.BytesIO()
    smp.image.save(buf, "JPEG", quality=int(rng.integers(80, 96)), optimize=False)
    return i, buf.getvalue(), smp.image.size, smp.boxes, smp.licence, smp.attribution, smp.meta["background"]


def generate(out, count: int, seed: int, catalog, photos=(), class_weights=None, workers: int = 0,
             photo_prob: float = 0.3, tile_prob: float = 0.0, closeup_prob: float = 0.0) -> dict:
    """Write `count` synthetic images to out/images/train, COCO labels to
    out/labels/train/annotations.json and out/manifest.csv. Image i uses rng seed (seed, i),
    so output does not depend on worker count or order."""
    from .catalog import class_index
    from .manifest import write_manifest

    out = Path(out)
    img_dir = out / "images" / "train"
    img_dir.mkdir(parents=True, exist_ok=True)
    names = list(class_index(catalog))
    images, anns, samples, rel = [], [], [], {}
    jobs = ((i, seed, catalog, tuple(photos), class_weights, photo_prob, tile_prob, closeup_prob) for i in range(count))
    if workers and workers > 1:
        import multiprocessing as mp

        pool = mp.get_context("fork").Pool(min(workers, 4))
        it = pool.imap(_one, jobs, chunksize=4)
    else:
        pool = None
        it = map(_one, jobs)
    aid = 1
    per_class = [0] * len(catalog)
    kinds: dict = {}
    for i, data, (w, h), boxes, licence, attribution, kind in it:
        name = f"synth_{i:06d}.jpg"
        (img_dir / name).write_bytes(data)
        images.append({"id": i + 1, "file_name": name, "width": w, "height": h})
        for cid, x, y, bw, bh in boxes:
            anns.append({"id": aid, "image_id": i + 1, "category_id": cid, "bbox": [x * w, y * h, bw * w, bh * h],
                         "area": bw * w * bh * h, "iscrowd": 0})
            aid += 1
            per_class[cid] += 1
        kinds[kind] = kinds.get(kind, 0) + 1
        path = str(img_dir / name)
        samples.append(Sample(path, list(boxes), "synthetic", licence, attribution, group_key=f"synth:{i}"))
        rel[path] = f"images/train/{name}"
    if pool:
        pool.close()
        pool.join()
    lab = out / "labels" / "train"
    lab.mkdir(parents=True, exist_ok=True)
    coco = {"images": images, "annotations": anns, "categories": [{"id": i, "name": n} for i, n in enumerate(names)]}
    (lab / "annotations.json").write_text(json.dumps(coco), encoding="utf-8")
    write_manifest(samples, "train", out / "manifest.csv", rel_to=rel)
    return {"images": count, "boxes": aid - 1, "per_class": dict(zip(names, per_class)), "backgrounds": kinds,
            "samples": samples}
