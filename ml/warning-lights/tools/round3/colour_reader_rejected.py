"""Read the lit colour of a detected lamp from its pixels.

A lit lamp is an emitter: its core clips toward white on a phone sensor, but the rim and halo keep
the true hue. So the reading uses only saturated pixels in and just around the box, weighted by
brightness, and votes between hue bands. Returns (colour, share) where share is the winning band's
fraction of the weighted vote; colour is None when too few coloured pixels are lit.
"""

from __future__ import annotations

import numpy as np

# OpenCV hue is 0..180 (degrees / 2). Bands in degrees.
BANDS = {"red": [(0, 22), (330, 360)], "amber": [(22, 62)], "green": [(80, 170)], "blue": [(170, 260)]}


def read_colour(img_bgr: np.ndarray, box, pad: float = 0.25, min_sat: int = 80, min_px: int = 6):
    import cv2

    x, y, w, h = box
    H, W = img_bgr.shape[:2]
    x0, y0 = int(max(0, x - pad * w)), int(max(0, y - pad * h))
    x1, y1 = int(min(W, x + w + pad * w)), int(min(H, y + h + pad * h))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None, 0.0
    hsv = cv2.cvtColor(img_bgr[y0:y1, x0:x1], cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
    hue, sat, val = hsv[:, 0] * 2.0, hsv[:, 1], hsv[:, 2]
    # lit: among the brighter half of the window, and saturated
    keep = (sat >= min_sat) & (val >= max(90.0, float(np.percentile(val, 60))))
    if keep.sum() < min_px:
        return None, 0.0
    wt = (val[keep] / 255.0) ** 2 * (sat[keep] / 255.0)
    hk = hue[keep]
    votes = {c: float(sum(wt[(hk >= a) & (hk < b)].sum() for a, b in bands)) for c, bands in BANDS.items()}
    tot = sum(votes.values()) or 1.0
    c = max(votes, key=votes.get)
    return c, votes[c] / tot
