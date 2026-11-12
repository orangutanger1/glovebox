"""Colour proposals: where a lit red or orange lamp could be, found without the detector.

A lit warning lamp is a small emitter: bright, saturated red to orange, and brighter than what is around it.
Finding such blobs is cheap and almost never misses a lit red lamp in a real photo (38/38 on the second check
set, 87/93 on the first). The detector is then run again on a window around each blob, so a 20 px lamp fills a
320 px input instead of being a few cells of the full-frame feature map (`crop_windows`, `uncrop`).
"""

from __future__ import annotations

import numpy as np


def red_blobs(img_bgr: np.ndarray, max_side: int = 1600, min_px: int = 6, max_frac: float = 0.2) -> list[tuple]:
    """(x0, y0, x1, y1) boxes of bright saturated red/orange spots brighter than their surround, image px."""
    import cv2

    h, w = img_bgr.shape[:2]
    s = min(1.0, max_side / max(h, w))
    im = cv2.resize(img_bgr, (int(w * s), int(h * s))) if s < 1 else img_bgr
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    red = ((H <= 22) | (H >= 160)) & (S >= 90) & (V >= 110)
    lit = (V.astype(np.int16) - cv2.blur(V, (31, 31)).astype(np.int16)) > 25
    m = (red & lit).astype(np.uint8)
    white = ((S < 90) & (V > 200)).astype(np.uint8)  # a blown-out core next to red is part of the lamp
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    m = m | (white & cv2.dilate(m, np.ones((7, 7), np.uint8)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, bw, bh, _ = st[i]
        if max(bw, bh) < min_px or bw * bh > max_frac * im.shape[0] * im.shape[1]:
            continue
        out.append((x / s, y / s, (x + bw) / s, (y + bh) / s))
    return out


def crop_windows(blobs: list[tuple], width: int, height: int, k: float = 4.0, min_side: float = 48,
                 max_crops: int = 80) -> list[tuple[int, int, int, int]]:
    """Square-ish windows k x the blob around each blob (largest blobs first), skipping a blob whose centre
    already sits well inside an earlier window of comparable scale."""
    made: list[tuple[int, int, int, int]] = []
    for b in sorted(blobs, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]))[:max_crops]:
        cx, cy, s = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, max(b[2] - b[0], b[3] - b[1])
        inside = any(c[0] + 0.2 * (c[2] - c[0]) <= cx <= c[2] - 0.2 * (c[2] - c[0])
                     and c[1] + 0.2 * (c[3] - c[1]) <= cy <= c[3] - 0.2 * (c[3] - c[1]) and (c[2] - c[0]) <= 8 * s
                     for c in made)
        if inside:
            continue
        side = max(k * s, min_side)
        x0, y0 = int(max(0, cx - side / 2)), int(max(0, cy - side / 2))
        x1, y1 = int(min(width, cx + side / 2)), int(min(height, cy + side / 2))
        if x1 - x0 >= 8 and y1 - y0 >= 8:
            made.append((x0, y0, x1, y1))
    return made


def uncrop(preds: list[dict], window: tuple, blobs: list[tuple], pad: float = 0.25) -> list[dict]:
    """Crop-frame predictions -> image frame, keeping only boxes centred on (or just around) a blob."""
    out = []
    for p in preds:
        x, y, w, h = p["bbox"]
        x, y = x + window[0], y + window[1]
        cx, cy = x + w / 2, y + h / 2
        if any(b[0] - pad * (b[2] - b[0]) <= cx <= b[2] + pad * (b[2] - b[0])
               and b[1] - pad * (b[3] - b[1]) <= cy <= b[3] + pad * (b[3] - b[1]) for b in blobs):
            out.append({**p, "bbox": [x, y, w, h]})
    return out
