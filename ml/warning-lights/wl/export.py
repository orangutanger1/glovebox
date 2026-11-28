"""ONNX export of the trained detectors and a pure-numpy decoder (Task 7). The app (src/warnings/decode.ts) mirrors
`preprocess`, `decode` and `multiclass_nms`; tests/test_export.py checks this path against Paddle's own predictions.

Exported without post-processing so one file serves every input size (640/832/1024 and 320 crops): Paddle bakes the
anchor grid into a post-processed export at its eval size. Outputs per FPN level (strides 8, 16, 32, 64), batch 1:
scores [1, HW, C] (already sigmoid and task-aligned) then regression [1, HW, 4 x (reg_max + 1)].
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

STRIDES = (8, 16, 32, 64)
REG_MAX = 7
CELL_OFFSET = 0.5
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
NMS = {"score_threshold": 0.025, "nms_top_k": 1000, "keep_top_k": 100, "nms_threshold": 0.6}


def resize_scales(w: int, h: int, size: int) -> tuple[float, float]:
    """ppdet Resize(keep_ratio): output side = int(s * side + 0.5); per-axis scale = output / input."""
    s = min(size / min(w, h), size / max(w, h))
    return int(s * w + 0.5) / w, int(s * h + 0.5) / h


def preprocess(img_bgr: np.ndarray, size: int) -> tuple[np.ndarray, tuple[float, float]]:
    """Paddle eval transform: keep-ratio bicubic resize to fit size x size, pad bottom/right with 114, RGB, ImageNet norm."""
    h, w = img_bgr.shape[:2]
    sx, sy = resize_scales(w, h, size)
    im = cv2.resize(img_bgr[:, :, ::-1], None, fx=sx, fy=sy, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    pad = np.full((size, size, 3), 114.0, np.float32)
    pad[: im.shape[0], : im.shape[1]] = im
    x = (pad / 255.0 - MEAN) / STD
    return x.transpose(2, 0, 1)[None].astype(np.float32), (sx, sy)


def decode(outputs: list[np.ndarray], size: int) -> tuple[np.ndarray, np.ndarray]:
    """Raw head outputs -> boxes [N, 4] (x0, y0, x1, y1 in input pixels) and scores [N, C]."""
    n = len(STRIDES)
    boxes, scores = [], []
    for i, st in enumerate(STRIDES):
        cls, reg = outputs[i][0], outputs[n + i][0]
        g = -(-size // st)
        ys, xs = np.mgrid[0:g, 0:g]
        ax = (xs.reshape(-1) + CELL_OFFSET).astype(np.float32)
        ay = (ys.reshape(-1) + CELL_OFFSET).astype(np.float32)
        r = reg.reshape(-1, 4, REG_MAX + 1)
        e = np.exp(r - r.max(-1, keepdims=True))
        d = (e / e.sum(-1, keepdims=True)) @ np.arange(REG_MAX + 1, dtype=np.float32)
        boxes.append(np.stack([ax - d[:, 0], ay - d[:, 1], ax + d[:, 2], ay + d[:, 3]], -1) * st)
        scores.append(cls)
    return np.concatenate(boxes), np.concatenate(scores)


def _iou(b: np.ndarray, bs: np.ndarray) -> np.ndarray:
    iw = np.clip(np.minimum(b[2], bs[:, 2]) - np.maximum(b[0], bs[:, 0]), 0, None)
    ih = np.clip(np.minimum(b[3], bs[:, 3]) - np.maximum(b[1], bs[:, 1]), 0, None)
    inter = iw * ih
    u = (b[2] - b[0]) * (b[3] - b[1]) + (bs[:, 2] - bs[:, 0]) * (bs[:, 3] - bs[:, 1]) - inter
    return np.where(u > 0, inter / np.maximum(u, 1e-12), 0)


def multiclass_nms(boxes: np.ndarray, scores: np.ndarray, p: dict = NMS) -> list[tuple[int, float, np.ndarray]]:
    """Paddle MultiClassNMS (normalized boxes, no +1): per class threshold, top-k, greedy NMS; then global keep_top_k."""
    out = []
    for c in range(scores.shape[1]):
        idx = np.nonzero(scores[:, c] > p["score_threshold"])[0]
        idx = idx[np.argsort(-scores[idx, c], kind="stable")][: p["nms_top_k"]]
        kept: list[int] = []
        for i in idx:
            if not kept or (_iou(boxes[i], boxes[kept]) <= p["nms_threshold"]).all():
                kept.append(i)
        out += [(c, float(scores[i, c]), boxes[i]) for i in kept]
    out.sort(key=lambda t: -t[1])
    return out[: p["keep_top_k"]]


def predict(session, img_bgr: np.ndarray, size: int, image_id: int = 0) -> list[dict]:
    """COCO result dicts in original-image pixels, like Paddle's eval bbox.json."""
    x, (sx, sy) = preprocess(img_bgr, size)
    outs = session.run(None, {session.get_inputs()[0].name: x})
    res = []
    for c, sc, b in multiclass_nms(*decode(outs, size)):
        b = b / np.array([sx, sy, sx, sy], np.float32)
        res.append({"image_id": image_id, "category_id": c, "bbox": [float(b[0]), float(b[1]), float(b[2] - b[0]), float(b[3] - b[1])],
                    "score": sc})
    return res


def export(run_dir: Path, config: Path, pd: Path, out: Path) -> Path:
    """Paddle weights -> inference model -> ONNX (opset 13), no post-processing."""
    tmp = out.parent / f"_pd_{run_dir.name}"
    subprocess.run([sys.executable, "tools/export_model.py", "-c", str(config), "-o", "use_gpu=false",
                    f"weights={run_dir / 'model' / 'best_model.pdparams'}", "export.post_process=False",
                    "export.nms=False", "TestReader.inputs_def.image_shape=[1,3,-1,-1]", "--output_dir", str(tmp)], cwd=pd, check=True)
    m = next(tmp.rglob("model.pdmodel")).parent
    p2o = Path(sys.executable).parent / "paddle2onnx"
    subprocess.run([str(p2o) if p2o.exists() else (shutil.which("paddle2onnx") or "paddle2onnx"), "--model_dir", str(m), "--model_filename", "model.pdmodel",
                    "--params_filename", "model.pdiparams", "--save_file", str(out), "--opset_version", "13"], check=True)
    return out
