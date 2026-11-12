"""Fuse detections from several views (models, input sizes, zoom-out, crops) by voting.

Merging views by NMS keeps each lamp's best score over all views, so every view's false positives get
through: with crops added that gave 2 false red alarms per photo. Here same-class boxes are clustered across
views (IoU >= `iou`) and a cluster scores the weighted mean of each view's best score, a view that saw nothing
counting 0. A lamp most views see stays high; a one-view fluke is diluted. Val mAP 0.655 -> 0.720.
"""

from __future__ import annotations

from collections import defaultdict


def _iou(a, b) -> float:
    ax1, ay1, bx1, by1 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw, ih = max(0.0, min(ax1, bx1) - max(a[0], b[0])), max(0.0, min(ay1, by1) - max(a[1], b[1]))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


def fuse(views: list[list[dict]], weights: list[float] | None = None, iou: float = 0.55,
         min_score: float = 0.05) -> list[dict]:
    """views: per-view prediction lists ({image_id, category_id, bbox xywh, score}). Returns fused predictions;
    a cluster keeps the box of its best-scoring member."""
    weights = weights or [1.0] * len(views)
    total = sum(weights)
    by = defaultdict(list)
    for v, ps in enumerate(views):
        for p in ps:
            if p["score"] >= min_score:
                by[(p["image_id"], p["category_id"])].append((p["score"], v, p["bbox"]))
    out = []
    for (iid, cid), ps in by.items():
        ps.sort(key=lambda t: -t[0])
        clusters: list[dict] = []
        for s, v, b in ps:
            for c in clusters:
                if _iou(b, c["box"]) >= iou:
                    c["v"][v] = max(c["v"].get(v, 0.0), s)
                    break
            else:
                clusters.append({"box": b, "v": {v: s}})
        for c in clusters:
            score = sum(s * weights[v] for v, s in c["v"].items()) / total
            out.append({"image_id": iid, "category_id": cid, "bbox": list(c["box"]), "score": score})
    return out
