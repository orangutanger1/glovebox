"""The lit look: a symbol drawn as light, not paint.

`light()` turns a shape (alpha) into emitted light of one of the catalog's lit
colours: the shape glows in that colour, its thick centre is pushed toward white
(an LED core clips on a phone camera), a blurred copy adds a halo, and the red and
blue channels of the halo are shifted a fraction of a pixel apart (lens colour
fringe).
The result is composited additively with `add_light`: light never darkens.
"""

from __future__ import annotations

import colorsys

import numpy as np
from PIL import Image

# Nominal hue (degrees) and saturation of each lit colour as a phone camera sees it.
HSV = {
    "red": (2.0, 0.93),
    "amber": (36.0, 0.96),
    "green": (130.0, 0.86),
    "blue": (215.0, 0.88),
    "white": (210.0, 0.04),
}


def colour_rgb(colour: str, hue_jitter: float = 0.0, rng=None) -> np.ndarray:
    """Linear-ish RGB (0..1) for a lit colour, hue jittered by up to +-hue_jitter degrees."""
    if colour not in HSV:
        raise ValueError(f"unknown lit colour {colour!r}")
    h, s = HSV[colour]
    if rng is not None and hue_jitter:
        h += float(rng.uniform(-hue_jitter, hue_jitter))
        if colour == "white":
            h = float(rng.uniform(25, 220))  # warm or cool white
            s = float(rng.uniform(0.0, 0.10))
        else:
            s = min(1.0, s * float(rng.uniform(0.92, 1.04)))
    return np.array(colorsys.hsv_to_rgb((h % 360) / 360.0, s, 1.0), np.float32)


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    import cv2

    if sigma <= 0.05:
        return a
    return cv2.GaussianBlur(a, (0, 0), sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_CONSTANT)


def _shift(a: np.ndarray, dx: float) -> np.ndarray:
    import cv2

    if abs(dx) < 1e-3:
        return a
    M = np.float32([[1, 0, dx], [0, 1, 0]])
    return cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def _fit(e: np.ndarray) -> np.ndarray:
    """Bring light above 1.0 back into range without changing its hue: scale the pixel so
    its brightest channel is 1, then lift it toward white just enough that no channel ends
    below its plainly clipped value. Blown highlights go white, never yellow or magenta,
    so the lit colour stays the class colour, and adding light never darkens a channel."""
    e = np.maximum(e, 0.0)
    mx = e.max(-1, keepdims=True)
    over = mx[..., 0] > 1.0
    if not over.any():
        return e
    v = e[over]
    m = mx[over]
    sc = v / m
    floor = np.minimum(v, 1.0)
    room = 1.0 - sc
    t = np.where(room > 1e-6, (floor - sc) / np.maximum(room, 1e-6), 0.0).max(-1, keepdims=True)
    t = np.clip(t, 0.0, 1.0)
    out = e.copy()
    out[over] = sc + room * t
    return out


def margin_for(glow_radius: float) -> int:
    return int(np.ceil(3.0 * glow_radius)) + 2


def _core(m: np.ndarray, size: int) -> np.ndarray:
    """0..1 weight of the blown-out LED core: the middle of each stroke (and only the
    central part of a large filled area), soft-edged."""
    import cv2

    inside = (m > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(inside, cv2.DIST_L2, 3)
    if d.max() <= 0:
        return np.zeros_like(m)
    r = d / d.max()
    k = np.clip((r - 0.35) / 0.45, 0, 1)
    k = k * k * (3 - 2 * k)
    return _blur(k.astype(np.float32), 0.4 + 0.01 * size) * m


def light(rgba, colour: str, glow_radius: float, core_clip: float, hue_jitter: float = 4.0, rng=None,
          glow_gain: float = 0.55, fringe: float = 0.5, intensity: float = 1.0) -> Image.Image:
    """Emitted light of a symbol. Input: RGBA whose alpha is the shape. Output: RGBA
    padded by margin_for(glow_radius) on every side; RGB is the light's colour and A its
    strength, to be added onto a background with add_light."""
    if not 0.6 <= core_clip <= 0.95:
        raise ValueError(f"core_clip {core_clip} outside 0.6-0.95")
    c = colour_rgb(colour, hue_jitter, rng)
    a = np.asarray(rgba, dtype=np.float32)[..., 3] / 255.0
    p = margin_for(glow_radius)
    m = np.pad(a, p)
    size = max(a.shape)
    # core: where the stroke is thick, blur stays high; push those pixels toward white
    k = _core(m, size)
    shape = c[None, None, :] * (1 - core_clip * k[..., None]) + core_clip * k[..., None]
    e = shape * (m * intensity)[..., None]
    g = glow_gain * _blur(m, glow_radius) + 0.12 * glow_gain * _blur(m, 3.0 * glow_radius)
    halo = c[None, None, :] * g[..., None]
    if fringe:  # lens colour fringe, on the halo only so the symbol itself keeps its hue
        halo[..., 0] = _shift(halo[..., 0], fringe)
        halo[..., 2] = _shift(halo[..., 2], -fringe)
    e = e + halo
    e = _fit(e)
    alpha = e.max(-1)
    rgb = e / np.maximum(alpha, 1e-6)[..., None]
    out = np.dstack([rgb, alpha[..., None]])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def add_light(bg: np.ndarray, lit, x: int, y: int, gain: float = 1.0) -> None:
    """bg (H, W, 3 float 0..1) += light, in place; (x, y) = top-left of the light image."""
    arr = np.asarray(lit, dtype=np.float32) / 255.0
    e = arr[..., :3] * arr[..., 3:4] * gain
    H, W = bg.shape[:2]
    h, w = e.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    region = bg[y0:y1, x0:x1]
    region += e[y0 - y : y1 - y, x0 - x : x1 - x]
    region[:] = _fit(region)
