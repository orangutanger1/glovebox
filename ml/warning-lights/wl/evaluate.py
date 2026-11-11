"""Detector scoring against the held-out real test set, per-class thresholds, and the acceptance gate.

Inputs are plain COCO: `gts` is an annotations dict (images, annotations, optional top-level
`ignore_regions` [{image_id, bbox}]), `preds` is a COCO results list [{image_id, category_id, bbox, score}]
(PaddleDetection `tools/eval.py --save_prediction_only` writes exactly this as bbox.json). Boxes are xywh.

Rules, all at IoU >= `iou` (0.5):
* **Red GT**: the annotation's `red` flag when present (test split: class severity `stop`, and for the
  `colour_decides` classes only a lamp observed lit red, see wl/label.is_red); without it (val has no
  colours) a GT is red when its class is `stop`. So tpms counts as red by class although its lamps are amber.
* **Red-class prediction**: a predicted class with severity `stop`. The model has no colour output, so a red
  GT read as another red class is a miss for recall but still a red reading.
* **red_recall**: red GTs matched by a same-class prediction scoring at or above that class's threshold.
* **red_to_nonred**: red GTs with *any* above-threshold prediction of a non-red class on them (also when a
  correct box exists too: the app would show both). This is the "red symbol labelled info/amber" failure.
* **Ignore regions are don't-care**: a prediction that matches no GT and has >= 50% of its area inside an
  ignore region is neither a TP nor an FP (dropped from AP and from the FP counts).
* **map50**: per-class AP (101-point interpolation, all predictions, no threshold) averaged over the
  classes that have at least one GT in the set.

Thresholds are tuned on **val only**, never on test (see `thresholds`). The acceptance decision is
`acceptance(full, harvested)`: the brief's `gate` (red_recall >= 0.90 and red_to_nonred == 0) on the full test
set AND red_recall >= 0.90 on the harvested-photos-only subset (controller ruling, 2026-11-10).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

DEFAULT_THR = 0.3
IGNORE_IOA = 0.5
GATE_RECALL = 0.90


# ---------------- geometry ----------------

def _iou(a, b) -> float:
    ax1, ay1, bx1, by1 = a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3]
    iw = min(ax1, bx1) - max(a[0], b[0])
    ih = min(ay1, by1) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter)


def _ioa(a, region) -> float:
    """Share of box a's area inside region."""
    iw = min(a[0] + a[2], region[0] + region[2]) - max(a[0], region[0])
    ih = min(a[1] + a[3], region[1] + region[3]) - max(a[1], region[1])
    if iw <= 0 or ih <= 0 or a[2] * a[3] <= 0:
        return 0.0
    return iw * ih / (a[2] * a[3])


# ---------------- helpers ----------------

def _is_red_class(cid: int, catalog) -> bool:
    return catalog[cid].severity == "stop"


def _is_red_gt(a: dict, catalog) -> bool:
    return bool(a["red"]) if "red" in a else _is_red_class(a["category_id"], catalog)


def _thr_of(thr, catalog):
    """thr: None, a float, or {class name: float} -> per class id list."""
    if thr is None:
        return [DEFAULT_THR] * len(catalog)
    if isinstance(thr, (int, float)):
        return [float(thr)] * len(catalog)
    return [float(thr.get(s.id, DEFAULT_THR)) for s in catalog]


def _index(gts: dict):
    by_img: dict[int, list] = {}
    for a in gts["annotations"]:
        if not a.get("iscrowd"):
            by_img.setdefault(a["image_id"], []).append(a)
    ign: dict[int, list] = {}
    for g in gts.get("ignore_regions") or []:
        ign.setdefault(g["image_id"], []).append(g["bbox"])
    return by_img, ign


def _ignored(p: dict, ign) -> bool:
    return any(_ioa(p["bbox"], r) >= IGNORE_IOA for r in ign.get(p["image_id"], ()))


def _match_class(preds_c: list, by_img, cid: int, iou: float, ign):
    """Greedy COCO-style matching of one class's predictions (any order in, score order out).
    Returns [(pred, status, gt_id)] in descending score, status 'tp' | 'fp' | 'ignore'. In greedy score
    order a prediction's status does not depend on lower-scoring ones, so cumulative counts give the
    numbers at every threshold."""
    used: set = set()
    out = []
    for p in sorted(preds_c, key=lambda q: -q["score"]):
        best, best_iou = None, iou
        for a in by_img.get(p["image_id"], ()):
            if a["category_id"] != cid or a["id"] in used:
                continue
            o = _iou(p["bbox"], a["bbox"])
            if o >= best_iou:
                best, best_iou = a, o
        if best is not None:
            used.add(best["id"])
            out.append((p, "tp", best["id"]))
        elif _ignored(p, ign):
            out.append((p, "ignore", None))
        else:
            out.append((p, "fp", None))
    return out


def _ap(statuses: list, n_gt: int) -> float:
    s = [x for x in statuses if x != "ignore"]
    if n_gt == 0:
        return float("nan")
    if not s:
        return 0.0
    tp = np.cumsum([x == "tp" for x in s])
    fp = np.cumsum([x == "fp" for x in s])
    rec = tp / n_gt
    prec = tp / np.maximum(tp + fp, 1)
    prec = np.maximum.accumulate(prec[::-1])[::-1]  # precision envelope
    pts = np.linspace(0, 1, 101)
    idx = np.searchsorted(rec, pts, side="left")
    return float(np.mean([prec[i] if i < len(prec) else 0.0 for i in idx]))


# ---------------- public ----------------

def subset(gts: dict, preds: list, image_ids) -> tuple[dict, list]:
    """The same COCO dict and predictions restricted to image_ids."""
    keep = set(image_ids)
    g = {**gts,
         "images": [i for i in gts["images"] if i["id"] in keep],
         "annotations": [a for a in gts["annotations"] if a["image_id"] in keep],
         "ignore_regions": [r for r in gts.get("ignore_regions") or [] if r["image_id"] in keep]}
    return g, [p for p in preds if p["image_id"] in keep]


def evaluate(preds: list, gts: dict, catalog, iou: float = 0.5, thr=None) -> dict:
    """mAP@0.5 (no threshold) plus the operating-point numbers at per-class thresholds `thr`."""
    C = len(catalog)
    th = _thr_of(thr, catalog)
    by_img, ign = _index(gts)
    n_gt = [0] * C
    for anns in by_img.values():
        for a in anns:
            n_gt[a["category_id"]] += 1
    by_cls: dict[int, list] = {}
    for p in preds:
        by_cls.setdefault(int(p["category_id"]), []).append(p)

    per_class, aps, matched = {}, [], {}
    for c in range(C):
        res = _match_class(by_cls.get(c, []), by_img, c, iou, ign)
        ap = _ap([s for _, s, _ in res], n_gt[c])
        kept = [(p, s, g) for p, s, g in res if p["score"] >= th[c]]
        tp = sum(s == "tp" for _, s, _ in kept)
        fp = sum(s == "fp" for _, s, _ in kept)
        for p, s, g in kept:
            if s == "tp":
                matched[g] = p
        per_class[catalog[c].id] = {"gt": n_gt[c], "tp": tp, "fp": fp, "ap": ap, "thr": th[c],
                                    "recall": tp / n_gt[c] if n_gt[c] else float("nan"),
                                    "precision": tp / (tp + fp) if tp + fp else float("nan")}
        if n_gt[c]:
            aps.append(ap)

    kept_by_img: dict[int, list] = {}
    for p in preds:
        if p["score"] >= th[int(p["category_id"])]:
            kept_by_img.setdefault(p["image_id"], []).append(p)

    conf = np.zeros((C + 1, C + 1), dtype=int)  # rows = GT class, cols = predicted, index C = background
    red_total = red_found = red_to_nonred = 0
    misses = []
    on_gt: set = set()
    for iid, anns in by_img.items():
        for a in anns:
            g = a["category_id"]
            cands = [(p, _iou(p["bbox"], a["bbox"])) for p in kept_by_img.get(iid, ())]
            cands = [(p, o) for p, o in cands if o >= iou]
            for p, _ in cands:
                on_gt.add(id(p))
            red = _is_red_gt(a, catalog)
            nonred_on = [p for p, _ in cands if not _is_red_class(int(p["category_id"]), catalog)]
            if red:
                red_total += 1
                red_found += a["id"] in matched
                red_to_nonred += bool(nonred_on)
            if a["id"] in matched:
                conf[g][g] += 1
                if red and nonred_on:
                    best = max(nonred_on, key=lambda q: q["score"])
                    misses.append({"kind": "red_to_nonred", "image_id": iid, "bbox": a["bbox"], "gt": g, "red": True,
                                   "pred": int(best["category_id"]), "score": best["score"]})
                continue
            if cands:
                best = max(cands, key=lambda t: t[0]["score"])[0]
                conf[g][int(best["category_id"])] += 1
                kind = "red_to_nonred" if red and nonred_on else "wrong_class"
                if kind == "red_to_nonred":
                    best = max(nonred_on, key=lambda q: q["score"])
                misses.append({"kind": kind, "image_id": iid, "bbox": a["bbox"], "gt": g, "red": red,
                               "pred": int(best["category_id"]), "score": best["score"]})
            else:
                conf[g][C] += 1
                misses.append({"kind": "missed", "image_id": iid, "bbox": a["bbox"], "gt": g, "red": red,
                               "pred": None, "score": 0.0})
    for iid, ps in kept_by_img.items():
        for p in ps:
            if id(p) not in on_gt and not _ignored(p, ign):
                conf[C][int(p["category_id"])] += 1
                misses.append({"kind": "false_positive", "image_id": iid, "bbox": p["bbox"], "gt": None,
                               "red": False, "pred": int(p["category_id"]), "score": p["score"]})
    rank = {"red_to_nonred": 0, "missed": 1, "wrong_class": 1, "false_positive": 3}
    misses.sort(key=lambda m: (rank[m["kind"]] - (m["red"] and m["kind"] != "red_to_nonred"),
                               -m["score"] if m["kind"] != "missed" else 0))
    return {"map50": float(np.mean(aps)) if aps else float("nan"),
            "red_recall": red_found / red_total if red_total else float("nan"),
            "red_total": red_total, "red_found": red_found, "red_to_nonred": int(red_to_nonred),
            "boxes": sum(n_gt), "per_class": per_class, "confusion": conf.tolist(), "misses": misses}


def thresholds(preds: list, gts: dict, catalog, iou: float = 0.5, default: float = DEFAULT_THR,
               red_min_precision: float = 0.8, floor: float = 0.05) -> dict[str, float]:
    """Per-class score thresholds, tuned on VAL predictions (never test).

    * Red (stop) classes: the lowest threshold whose val precision is >= red_min_precision (max recall on the
      costly classes), floored at `floor`; if precision never gets there, the max-F1 threshold.
    * Other classes: the max-F1 threshold, raised just above the highest score that class ever puts on a red
      val GT, so with these thresholds val has zero red -> non-red.
    * A class with no val GT or no prediction: `default` (the non-red ones still get the red-safety raise).
    """
    by_img, ign = _index(gts)
    n_gt = [0] * len(catalog)
    for anns in by_img.values():
        for a in anns:
            n_gt[a["category_id"]] += 1
    red_gts = [a for anns in by_img.values() for a in anns if _is_red_gt(a, catalog)]
    by_cls: dict[int, list] = {}
    for p in preds:
        by_cls.setdefault(int(p["category_id"]), []).append(p)
    out = {}
    for c, sym in enumerate(catalog):
        res = [(p, s) for p, s, _ in _match_class(by_cls.get(c, []), by_img, c, iou, ign) if s != "ignore"]
        t = default
        if res and n_gt[c]:
            scores = np.array([p["score"] for p, _ in res])
            tp = np.cumsum([s == "tp" for _, s in res])
            fp = np.cumsum([s == "fp" for _, s in res])
            prec, rec = tp / (tp + fp), tp / n_gt[c]
            f1 = 2 * prec * rec / np.maximum(prec + rec, 1e-9)
            t = float(scores[int(np.argmax(f1))])
            if _is_red_class(c, catalog):
                ok = np.nonzero(prec >= red_min_precision)[0]
                if len(ok):
                    t = float(scores[ok[-1]])  # descending scores: the last index is the lowest threshold
                t = max(t, floor)
        if not _is_red_class(c, catalog):
            offend = [p["score"] for p in by_cls.get(c, []) for a in red_gts
                      if a["image_id"] == p["image_id"] and _iou(p["bbox"], a["bbox"]) >= iou]
            if offend:
                t = max(t, float(np.nextafter(max(offend), 1.0)))
        out[sym.id] = float(t)
    return out


def gate(metrics: dict) -> bool:
    """The brief's bar for one set: >= 90% of red symbols found and none read as a non-red symbol."""
    return bool(metrics["red_recall"] >= GATE_RECALL and metrics["red_to_nonred"] == 0)


def acceptance(full: dict, harvested: dict) -> bool:
    """The decision (controller ruling, stricter than the brief): gate() on the full test set AND red recall
    >= 0.90 on the harvested photos alone (the non-Roboflow test images, the real-dashboard photos)."""
    return gate(full) and bool(harvested["red_recall"] >= GATE_RECALL)


# ---------------- test-set subsets ----------------

# Task 5 review: photos whose red calls were halo judgements (blown-out lamps with a red fringe)
AMBIGUOUS_STEMS = ("a338de8868", "4300c04873", "f0d561d077", "2f30b2a8c3")


def harvested_ids(gts: dict) -> set:
    """Non-Roboflow test images (the Roboflow ones are named rf-*)."""
    return {i["id"] for i in gts["images"] if not i["file_name"].startswith("rf-")}


def unambiguous_ids(gts: dict) -> set:
    return {i["id"] for i in gts["images"] if Path(i["file_name"]).stem not in AMBIGUOUS_STEMS}


def score_run(val_preds: list, val_gts: dict, test_preds: list, test_gts: dict, catalog) -> dict:
    """Thresholds from val, then the test set scored whole, harvested-only and unambiguous-only."""
    th = thresholds(val_preds, val_gts, catalog)
    val = evaluate(val_preds, val_gts, catalog, thr=th)
    full = evaluate(test_preds, test_gts, catalog, thr=th)
    hg, hp = subset(test_gts, test_preds, harvested_ids(test_gts))
    ug, up = subset(test_gts, test_preds, unambiguous_ids(test_gts))
    harv = evaluate(hp, hg, catalog, thr=th)
    unamb = evaluate(up, ug, catalog, thr=th)
    return {"thresholds": th, "val": val, "test": full, "harvested": harv, "unambiguous": unamb,
            "gate_full": gate(full), "gate_harvested_recall": bool(harv["red_recall"] >= GATE_RECALL),
            "pass": acceptance(full, harv)}


# ---------------- pictures ----------------

def confusion_png(conf, names: list[str], out, title: str = "") -> Path:
    """Confusion matrix (rows = GT, cols = prediction, last = background), log-shaded, PIL only."""
    from PIL import Image, ImageDraw

    m = np.asarray(conf)
    labels = list(names) + ["(none)"]
    n, cell, left, top = len(labels), 18, 150, 160
    img = Image.new("RGB", (left + n * cell + 10, top + n * cell + 30), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((5, 5), (title + "  rows = ground truth, cols = prediction")[:120], fill=(0, 0, 0))
    mx = np.log1p(m.max()) if m.max() else 1.0
    for i in range(n):
        d.text((5, top + i * cell + 3), labels[i][:22], fill=(0, 0, 0))
        tx = left + i * cell + 4
        for k, ch in enumerate(labels[i][:16]):
            d.text((tx, 20 + k * 8.5), ch, fill=(0, 0, 0))
        for j in range(n):
            v = int(m[i][j])
            x0, y0 = left + j * cell, top + i * cell
            if v:
                s = np.log1p(v) / mx
                col = (int(255 * (1 - s)), int(255 * (1 - s)), 255) if i == j else (255, int(255 * (1 - s)),
                                                                                    int(255 * (1 - s)))
                d.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=col)
                d.text((x0 + 2, y0 + 4), str(v) if v < 100 else "99+", fill=(0, 0, 0))
            d.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], outline=(225, 225, 225))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def worst_sheet(misses: list, gts: dict, image_dir, names: list[str], out, n: int = 20, tile: int = 220) -> Path:
    """Contact sheet of the n worst misses (red -> non-red first, then missed red lamps, other misses, then the
    most confident false positives): each a crop with context, GT in green, prediction in magenta."""
    from PIL import Image, ImageDraw

    files = {i["id"]: i["file_name"] for i in gts["images"]}
    sel = misses[:n]
    cols = 5
    rows = max(1, (len(sel) + cols - 1) // cols)
    lab = 34
    sheet = Image.new("RGB", (cols * tile, rows * (tile + lab)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for k, m in enumerate(sel):
        x, y, w, h = m["bbox"]
        with Image.open(Path(image_dir) / files[m["image_id"]]) as im:
            im = im.convert("RGB")
            pad = 1.5 * max(w, h, 8)
            box = (int(x - pad), int(y - pad), int(x + w + pad), int(y + h + pad))
            crop = im.crop(box)
            dd = ImageDraw.Draw(crop)
            dd.rectangle([x - box[0], y - box[1], x - box[0] + w, y - box[1] + h],
                         outline=(0, 255, 0) if m["gt"] is not None else (255, 0, 255), width=2)
            crop = crop.resize((tile - 4, tile - 4))
        tx, ty = (k % cols) * tile, (k // cols) * (tile + lab)
        sheet.paste(crop, (tx + 2, ty + 2))
        gt = names[m["gt"]] if m["gt"] is not None else "-"
        pr = f"{names[m['pred']]} {m['score']:.2f}" if m["pred"] is not None else "nothing"
        d.text((tx + 3, ty + tile + 2), f"{k + 1}. {m['kind']}{' RED' if m['red'] else ''}"[:36], fill=(255, 200, 0))
        d.text((tx + 3, ty + tile + 17), f"{gt} -> {pr}"[:36], fill=(255, 255, 255))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out
