from pathlib import Path

from wl.catalog import class_index, load_catalog
from wl.postprocess import merge, nms, red_priority

HERE = Path(__file__).resolve().parents[1]
CAT = load_catalog(HERE / "classes.yaml")
IDX = class_index(CAT)
BRAKE, PARK, OIL, SEAT = IDX["brake_system"], IDX["parking_brake"], IDX["oil_pressure"], IDX["seat_belt"]


def _p(cid, box, score, iid=1):
    return {"image_id": iid, "category_id": cid, "bbox": list(box), "score": score}


def test_nms_keeps_best_per_class_and_separate_boxes():
    ps = [_p(OIL, (0, 0, 10, 10), 0.9), _p(OIL, (1, 1, 10, 10), 0.5), _p(OIL, (50, 50, 10, 10), 0.4),
          _p(SEAT, (1, 1, 10, 10), 0.3)]
    out = nms(ps)
    assert sorted(p["score"] for p in out) == [0.3, 0.4, 0.9]


def test_merge_unions_passes_then_nms():
    a, b = [_p(OIL, (0, 0, 10, 10), 0.6)], [_p(OIL, (0, 0, 10, 10), 0.8), _p(OIL, (40, 0, 10, 10), 0.3)]
    assert sorted(p["score"] for p in merge(a, b)) == [0.3, 0.8]


def test_red_priority_drops_milder_lookalike():
    # brake (!) read as parking brake (P) too: the red reading wins even when it scores lower
    ps = [_p(PARK, (0, 0, 10, 10), 0.9), _p(BRAKE, (0, 0, 10, 10), 0.5)]
    assert [p["category_id"] for p in red_priority(ps, CAT)] == [BRAKE]


def test_red_priority_keeps_nonred_when_red_is_weak_or_elsewhere():
    weak = [_p(PARK, (0, 0, 10, 10), 0.9), _p(BRAKE, (0, 0, 10, 10), 0.3)]  # 0.3 < 0.5 x 0.9
    assert len(red_priority(weak, CAT)) == 2
    apart = [_p(SEAT, (0, 0, 10, 10), 0.9), _p(OIL, (30, 0, 10, 10), 0.9)]
    assert len(red_priority(apart, CAT)) == 2
    other_image = [_p(SEAT, (0, 0, 10, 10), 0.9, iid=1), _p(OIL, (0, 0, 10, 10), 0.9, iid=2)]
    assert len(red_priority(other_image, CAT)) == 2
