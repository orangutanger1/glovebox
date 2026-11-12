"""Zoomed-out copy of the val split, for threshold tuning that matches the test distribution.

Val (like train) is mostly close-ups: median symbol 13% of the long side, while harvested test lamps are a median
3%, and a detector scores small lamps lower. Thresholds tuned on val alone are therefore set for close-ups. This
writes each val image shrunk by a factor in [lo, hi] onto a dark canvas of the original size, at a seeded random
position (labels scaled with it), to data/v1-valzoom/{images,labels}/val. No test data is involved.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


def build_valzoom(data: Path, seed: int, lo: float = 2.0, hi: float = 4.0, fill: int = 30) -> dict:
    import cv2

    src, out = Path(data) / "v1", Path(data) / "v1-valzoom"
    coco = json.loads((src / "labels" / "val" / "annotations.json").read_text(encoding="utf-8"))
    (out / "images" / "val").mkdir(parents=True, exist_ok=True)
    (out / "labels" / "val").mkdir(parents=True, exist_ok=True)
    by_img: dict = {}
    for a in coco["annotations"]:
        by_img.setdefault(a["image_id"], []).append(a)
    anns = []
    for im in coco["images"]:
        rng = np.random.default_rng([seed, int(im["id"])])
        img = cv2.imread(str(src / "images" / "val" / im["file_name"]))
        H, W = img.shape[:2]
        k = float(rng.uniform(lo, hi))
        w, h = max(1, round(W / k)), max(1, round(H / k))
        x0, y0 = int(rng.integers(0, W - w + 1)), int(rng.integers(0, H - h + 1))
        canvas = np.full_like(img, fill)
        canvas[y0:y0 + h, x0:x0 + w] = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(out / "images" / "val" / im["file_name"]), canvas, [cv2.IMWRITE_JPEG_QUALITY, 92])
        sx, sy = w / W, h / H
        for a in by_img.get(im["id"], []):
            x, y, bw, bh = a["bbox"]
            anns.append({**a, "bbox": [x0 + x * sx, y0 + y * sy, bw * sx, bh * sy], "area": bw * sx * bh * sy})
    (out / "labels" / "val" / "annotations.json").write_text(json.dumps({**coco, "annotations": anns}), encoding="utf-8")
    return {"images": len(coco["images"]), "boxes": len(anns)}
