from pathlib import Path

import pytest

from wl.catalog import class_index, load_catalog
from wl.evaluate import acceptance, evaluate, gate, subset, thresholds

HERE = Path(__file__).resolve().parents[1]
CAT = load_catalog(HERE / "classes.yaml")
IDX = class_index(CAT)
OIL, CHARGING, CEL, ABS = IDX["oil_pressure"], IDX["charging"], IDX["check_engine"], IDX["abs"]


def _gts(anns, images=1, ignore=()):
    ims = [{"id": i + 1, "file_name": f"img{i + 1}.jpg", "width": 1000, "height": 1000} for i in range(images)]
    out = []
    for k, (iid, cid, box, *rest) in enumerate(anns):
        a = {"id": k + 1, "image_id": iid, "category_id": cid, "bbox": list(box), "iscrowd": 0}
        if rest:
            a["red"] = rest[0]
        out.append(a)
    return {"images": ims, "annotations": out, "ignore_regions": [{"image_id": i, "bbox": list(b)} for i, b in ignore],
            "categories": [{"id": i, "name": s.id} for i, s in enumerate(CAT)]}


def _p(iid, cid, box, score):
    return {"image_id": iid, "category_id": cid, "bbox": list(box), "score": score}


A, B, C, D = (10, 10, 50, 50), (200, 10, 50, 50), (400, 10, 50, 50), (600, 10, 50, 50)


def test_red_recall():
    gts = _gts([(1, OIL, A), (1, CHARGING, B), (1, OIL, C)])
    preds = [_p(1, OIL, A, 0.9), _p(1, CHARGING, (202, 12, 50, 50), 0.8)]
    m = evaluate(preds, gts, CAT)
    assert m["red_recall"] == pytest.approx(2 / 3, abs=1e-3)
    assert m["red_total"] == 3
    assert m["red_to_nonred"] == 0


def test_red_to_nonred_counts_mislabel():
    gts = _gts([(1, OIL, A), (1, CEL, B)])
    preds = [_p(1, CEL, A, 0.9), _p(1, CEL, B, 0.9)]  # the red oil lamp read as check-engine (amber)
    m = evaluate(preds, gts, CAT)
    assert m["red_to_nonred"] == 1
    assert m["red_recall"] == 0.0
    assert m["confusion"][OIL][CEL] == 1


def test_red_to_nonred_ignores_red_class_confusion():
    # charging read as oil pressure: a miss for recall, but still a red reading, not red -> non-red
    m = evaluate([_p(1, OIL, A, 0.9)], _gts([(1, CHARGING, A)]), CAT)
    assert m["red_to_nonred"] == 0 and m["red_recall"] == 0.0


def test_colour_decides_uses_observed_colour():
    brake = IDX["brake_system"]
    gts = _gts([(1, brake, A, False), (1, brake, B, True)])  # amber brake lamp, red brake lamp
    m = evaluate([_p(1, brake, B, 0.9)], gts, CAT)
    assert m["red_total"] == 1 and m["red_recall"] == 1.0


def test_gate_pass_and_fail():
    assert gate({"red_recall": 0.90, "red_to_nonred": 0}) is True
    assert gate({"red_recall": 0.95, "red_to_nonred": 1}) is False
    assert gate({"red_recall": 0.89, "red_to_nonred": 0}) is False


def test_acceptance_needs_full_and_harvested():
    ok = {"red_recall": 0.93, "red_to_nonred": 0}
    assert acceptance(ok, {"red_recall": 0.91, "red_to_nonred": 0}) is True
    assert acceptance(ok, {"red_recall": 0.80, "red_to_nonred": 0}) is False  # harvested photos fail
    assert acceptance({"red_recall": 0.93, "red_to_nonred": 1}, {"red_recall": 0.95, "red_to_nonred": 0}) is False


def test_thresholds_red_no_confusion():
    # val: the red oil lamp at A has a weak correct box and a stronger check-engine box on top of it
    gts = _gts([(1, OIL, A), (1, CEL, B), (1, CEL, C)])
    preds = [_p(1, OIL, A, 0.4), _p(1, CEL, A, 0.6), _p(1, CEL, B, 0.9), _p(1, CEL, C, 0.85)]
    th = thresholds(preds, gts, CAT)
    assert th[CAT[CEL].id] > 0.6  # high enough that check-engine never lands on a red lamp
    assert th[CAT[OIL].id] <= 0.4  # red classes: low threshold, the red lamp is still found
    m = evaluate(preds, gts, CAT, thr=th)
    assert m["red_to_nonred"] == 0 and m["red_recall"] == 1.0
    assert set(th) == {s.id for s in CAT}


def test_thresholds_red_respect_precision():
    # many confident false oil-pressure boxes: the red threshold rises above them
    gts = _gts([(1, OIL, A)])
    preds = [_p(1, OIL, A, 0.9)] + [_p(1, OIL, (100 + 60 * k, 600, 40, 40), 0.3) for k in range(8)]
    th = thresholds(preds, gts, CAT)
    assert 0.3 < th[CAT[OIL].id] <= 0.9


def test_ignore_region_is_dont_care():
    gts = _gts([(1, ABS, A)], ignore=[(1, (590, 0, 80, 80))])
    preds = [_p(1, ABS, A, 0.9), _p(1, ABS, D, 0.95)]  # second box sits on a text lamp marked ignore
    m = evaluate(preds, gts, CAT)
    assert m["per_class"]["abs"]["fp"] == 0
    assert m["per_class"]["abs"]["ap"] == pytest.approx(1.0, abs=1e-3)
    assert m["map50"] == pytest.approx(1.0, abs=1e-3)


def test_map_counts_false_positives():
    gts = _gts([(1, ABS, A)])
    preds = [_p(1, ABS, D, 0.95), _p(1, ABS, A, 0.9)]  # a confident FP ranks above the TP
    m = evaluate(preds, gts, CAT)
    assert 0.4 < m["map50"] < 0.6


def test_subset_filters_images_and_preds():
    gts = _gts([(1, OIL, A), (2, OIL, A)], images=2)
    preds = [_p(1, OIL, A, 0.9), _p(2, CEL, A, 0.9)]
    g2, p2 = subset(gts, preds, {2})
    assert [a["image_id"] for a in g2["annotations"]] == [2] and len(p2) == 1
    m = evaluate(p2, g2, CAT)
    assert m["red_total"] == 1 and m["red_to_nonred"] == 1
