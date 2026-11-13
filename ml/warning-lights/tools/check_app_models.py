"""Check the app ONNX files (tools/make_app_models.py) against the Python reference on real photos:
- detector-with-preparation vs export.preprocess + plain detector, for full views at each size, crops, zoom-out;
- wl-blobs mask + connected components vs proposals.red_blobs.
  .venv/bin/python tools/check_app_models.py export/app photo.jpg [...]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wl.export import preprocess, resize_scales  # noqa: E402
from wl.proposals import red_blobs  # noqa: E402

A = -0.75


def taps(dst: int, scale: float, n: int, off: int, limit: int) -> tuple[np.ndarray, np.ndarray]:
    """pixels.ts cubicTaps, then view -> photo index, out-of-photo -> `limit` (the fill row/column)."""
    idx = np.zeros(dst * 4, np.int32)
    w = np.zeros((dst, 4), np.float32)
    for i in range(dst):
        f = (i + 0.5) / scale - 0.5
        b = int(np.floor(f))
        t = f - b
        c = [((A * (t + 1) - 5 * A) * (t + 1) + 8 * A) * (t + 1) - 4 * A,
             ((A + 2) * t - (A + 3)) * t * t + 1,
             ((A + 2) * (1 - t) - (A + 3)) * (1 - t) * (1 - t) + 1]
        c.append(1 - sum(c))
        for k in range(4):
            v = min(n - 1, max(0, b - 1 + k)) + off
            idx[i * 4 + k] = v if 0 <= v < limit else limit
            w[i, k] = c[k]
    return idx, w


def feeds(rgba: np.ndarray, rect, size: int, fill: int = 114) -> tuple[dict, tuple[float, float]]:
    H, W = rgba.shape[:2]
    x0, y0, x1, y1 = rect
    vw, vh = x1 - x0, y1 - y0
    sx, sy = resize_scales(vw, vh, size)
    rw, rh = int(sx * vw + 0.5), int(sy * vh + 0.5)
    xi, xw = taps(rw, sx, vw, x0, W)
    yi, yw = taps(rh, sy, vh, y0, H)
    return {
        "rgba": rgba, "fill": np.array([fill], np.uint8),
        "xi": xi, "xw": xw[:, :, None], "yi": yi, "yw": yw[:, :, None, None],
        "size": np.array([size], np.int32),
    }, (sx, sy)


def ref_view(bgr: np.ndarray, rect, size: int, fill: int = 114) -> np.ndarray:
    """The Python policy's view: crop (or canvas with fill) then export.preprocess."""
    H, W = bgr.shape[:2]
    x0, y0, x1, y1 = rect
    canvas = np.full((y1 - y0, x1 - x0, 3), fill, np.uint8)
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    canvas[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] = bgr[cy0:cy1, cx0:cx1]
    return preprocess(canvas, size)[0]


def main() -> None:
    app = Path(sys.argv[1])
    so = ort.SessionOptions()
    plain = ort.InferenceSession(str(Path(__file__).resolve().parents[1] / "export/wl-d.onnx"), providers=["CPUExecutionProvider"])
    merged = ort.InferenceSession(str(app / "wl-d.onnx"), so, providers=["CPUExecutionProvider"])
    blobs = ort.InferenceSession(str(app / "wl-blobs.onnx"), so, providers=["CPUExecutionProvider"])
    worst = 0.0
    for p in sys.argv[2:]:
        bgr = cv2.imread(p)
        s = min(1.0, 1600 / max(bgr.shape[:2]))
        if s < 1:
            bgr = cv2.resize(bgr, (int(bgr.shape[1] * s), int(bgr.shape[0] * s)))
        H, W = bgr.shape[:2]
        rgba = np.ascontiguousarray(np.concatenate([bgr[..., ::-1], np.full((H, W, 1), 255, np.uint8)], 2))
        Wz, Hz = int(W * 2.5), int(H * 2.5)
        ox, oy = (Wz - W) // 2, (Hz - H) // 2
        views = [((0, 0, W, H), 640, 114), ((0, 0, W, H), 832, 114), ((0, 0, W, H), 1024, 114),
                 ((-ox, -oy, Wz - ox, Hz - oy), 640, 30), ((W // 3, H // 3, W // 3 + 90, H // 3 + 70), 320, 114)]
        for rect, size, fill in views:
            f, _ = feeds(rgba, rect, size, fill)
            t = time.time()
            out_m = merged.run(None, f)
            dt = time.time() - t
            x = ref_view(bgr, rect, size, fill)
            out_p = plain.run(None, {plain.get_inputs()[0].name: x})
            d = max(float(np.abs(a - b).max()) for a, b in zip(out_m, out_p))
            worst = max(worst, d)
            print(f"{Path(p).name} view {rect} @{size}: max |head diff| {d:.4f}  ({dt * 1000:.0f} ms)")
        t = time.time()
        mask = blobs.run(None, {"rgba": rgba})[0]
        dt = time.time() - t
        n, _, st, _ = cv2.connectedComponentsWithStats(mask, 8)
        got = sorted((int(x), int(y), int(x + bw), int(y + bh)) for x, y, bw, bh, _ in st[1:]
                     if max(bw, bh) >= 6 and bw * bh <= 0.2 * H * W)
        ref = sorted(tuple(int(round(v)) for v in b) for b in red_blobs(bgr))
        print(f"{Path(p).name} blobs: onnx {len(got)} ref {len(ref)} same={got == ref} ({dt * 1000:.0f} ms)")
    print("worst head diff", worst)


if __name__ == "__main__":
    main()
