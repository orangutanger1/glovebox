"""Detector post-processing shared by evaluation and the app's detector wrapper (Task 10 must mirror it).

* `merge`: union of several prediction lists (multi-scale or tiled passes over the same images), then
  per-class greedy NMS. Boxes are COCO xywh, predictions are COCO result dicts.
* `red_priority`: safety-first suppression. A non-red box that covers the same lamp as a red-class box
  (IoU >= `iou`) whose score is at least `ratio` x its own is dropped: when the model hesitates between a
  stop-severity symbol and a milder look-alike (brake (!) vs parking brake (P), tiny icons), the app shows
  the more urgent reading. Same rule as the catalog's "more urgent level wins".
"""

from __future__ import annotations

from collections import defaultdict

from wl.evaluate import _iou


def nms(preds: list, iou: float = 0.6) -> list:
    """Greedy per-image, per-class NMS."""
    groups: dict = defaultdict(list)
    for p in preds:
        groups[(p["image_id"], int(p["category_id"]))].append(p)
    out = []
    for g in groups.values():
        kept: list = []
        for p in sorted(g, key=lambda q: -q["score"]):
            if all(_iou(p["bbox"], k["bbox"]) < iou for k in kept):
                kept.append(p)
        out += kept
    return out


def merge(*pred_lists: list, iou: float = 0.6) -> list:
    return nms([p for preds in pred_lists for p in preds], iou)


def red_priority(preds: list, catalog, iou: float = 0.5, ratio: float = 0.5) -> list:
    red = {i for i, s in enumerate(catalog) if s.severity == "stop"}
    by_img: dict = defaultdict(list)
    for p in preds:
        by_img[p["image_id"]].append(p)
    out = []
    for ps in by_img.values():
        reds = [q for q in ps if int(q["category_id"]) in red]
        for p in ps:
            if int(p["category_id"]) not in red and any(
                    q["score"] >= ratio * p["score"] and _iou(p["bbox"], q["bbox"]) >= iou for q in reds):
                continue
            out.append(p)
    return out


def lamps(preds: list, iou: float = 0.3) -> list[dict]:
    """Fused predictions of every class -> lamps (round 4, replaces red_priority in the policy): greedy by score,
    a box joins the lamp whose best box it overlaps (IoU >= iou); a lamp keeps each class's best score.
    Returns [{image_id, bbox, cands: [(category_id, score), ...] best first}]. Mirrors src/warnings/postprocess.ts."""
    out: list[dict] = []
    for p in sorted(preds, key=lambda q: -q["score"]):
        for L in out:
            if L["image_id"] == p["image_id"] and _iou(p["bbox"], L["bbox"]) >= iou:
                if all(c != p["category_id"] for c, _ in L["cands"]):
                    L["cands"].append((p["category_id"], p["score"]))
                break
        else:
            out.append({"image_id": p["image_id"], "bbox": list(p["bbox"]), "cands": [(p["category_id"], p["score"])]})
    return out
