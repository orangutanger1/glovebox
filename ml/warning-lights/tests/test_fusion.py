from wl.fusion import fuse


def _p(box, score, cid=1, iid=1):
    return {"image_id": iid, "category_id": cid, "bbox": list(box), "score": score}


def test_seen_by_all_views_keeps_its_score():
    out = fuse([[_p((0, 0, 10, 10), 0.8)], [_p((1, 0, 10, 10), 0.6)]])
    assert len(out) == 1 and abs(out[0]["score"] - 0.7) < 1e-9 and out[0]["bbox"] == [0, 0, 10, 10]


def test_one_view_fluke_is_diluted():
    out = fuse([[_p((0, 0, 10, 10), 0.9)], [], [], []])
    assert abs(out[0]["score"] - 0.225) < 1e-9


def test_classes_and_images_and_places_stay_apart():
    out = fuse([[_p((0, 0, 10, 10), 0.8, cid=1), _p((0, 0, 10, 10), 0.8, cid=2), _p((50, 50, 10, 10), 0.8),
                 _p((0, 0, 10, 10), 0.8, iid=2)]])
    assert len(out) == 4


def test_weights():
    out = fuse([[_p((0, 0, 10, 10), 1.0)], []], weights=[1.0, 3.0])
    assert abs(out[0]["score"] - 0.25) < 1e-9
