"""The frozen warning-light reading policy for one photo, end to end from the ONNX models (the spec for the app's
detect(), src/warnings/detect.ts). Parameters come from src/warnings/model.json.

Views per model: the photo at each of `sizes`, the photo centred on a `zoom_out.factor` x canvas at
`zoom_out.size`, and windows around red blobs at `crops.size`. All views are fused by mean (a view that saw nothing
counts 0), grouped into lamps, then per-class thresholds on each lamp's best class.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from wl.catalog import load_catalog
from wl.export import predict
from wl.fusion import fuse
from wl.postprocess import lamps
from wl.proposals import crop_windows, red_blobs, uncrop

APP = Path(__file__).resolve().parents[3]


class Policy:
    def __init__(self, model_dir: Path, meta: Path = APP / "src/warnings/model.json", catalog: Path | None = None):
        import onnxruntime as ort

        self.m = json.loads(Path(meta).read_text())
        self.sessions = [ort.InferenceSession(str(Path(model_dir) / f)) for f in self.m["models"]]
        self.cat = load_catalog(catalog or Path(__file__).resolve().parents[1] / "classes.yaml")

    def views(self, img: np.ndarray) -> list[list[dict]]:
        m, h, w = self.m, *img.shape[:2]
        z = m["zoom_out"]
        H, W = int(h * z["factor"]), int(w * z["factor"])
        y0, x0 = (H - h) // 2, (W - w) // 2
        canvas = np.full((H, W, 3), z["fill"], np.uint8)
        canvas[y0:y0 + h, x0:x0 + w] = img
        c = m["crops"]
        blobs = red_blobs(img, max_side=c["blob_max_side"])
        wins = crop_windows(blobs, w, h, k=c["k"], min_side=c["min_side"], max_crops=c["max_crops"])
        out = []
        for s in self.sessions:
            out += [predict(s, img, size) for size in m["sizes"]]
            zo = predict(s, canvas, z["size"])
            out.append([{**p, "bbox": [p["bbox"][0] - x0, p["bbox"][1] - y0, *p["bbox"][2:]]} for p in zo])
        for s in self.sessions:
            cr = []
            for win in wins:
                local = predict(s, np.ascontiguousarray(img[win[1]:win[3], win[0]:win[2]]), c["size"])
                cr += uncrop(local, win, blobs)
            out.append(cr)
        return out

    def read(self, img: np.ndarray, image_id: int = 0) -> list[dict]:
        """One prediction per lamp (its best class; all scores, `cands` = every class on the lamp); thresholds are
        applied by the caller/app."""
        f = self.m["fusion"]
        views = [[{**p, "image_id": image_id} for p in v] for v in self.views(img)]
        ls = lamps(fuse(views, iou=f["iou"], min_score=f["min_score"]), iou=self.m["lamps"]["iou"])
        return [{"image_id": L["image_id"], "category_id": L["cands"][0][0], "score": L["cands"][0][1], "bbox": L["bbox"],
                 "cands": L["cands"]} for L in ls]

    def detections(self, img: np.ndarray) -> list[dict]:
        th, ids = self.m["thresholds"], self.m["classes"]
        return [p for p in self.read(img) if p["score"] >= th[ids[p["category_id"]]]]
