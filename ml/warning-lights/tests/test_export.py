import json
from pathlib import Path

import numpy as np
import pytest

from wl.catalog import load_catalog
from wl.export import REG_MAX, STRIDES, decode, multiclass_nms, resize_scales

HERE = Path(__file__).resolve().parents[1]
APP = HERE.parents[1]


def test_resize_scales_round_like_ppdet():
    sx, sy = resize_scales(1600, 1067, 640)
    assert (round(1600 * sx), round(1067 * sy)) == (640, 427)
    assert sy == 427 / 1067  # not 640 / 1600: ppdet scales each axis to its rounded side


def _raw(size, ncls, hot):
    """Raw head outputs with one confident box: level 0, cell `hot`, distances (2, 3, 4, 5) cells."""
    cls, reg = [], []
    for st in STRIDES:
        g = -(-size // st)
        c = np.zeros((1, g * g, ncls), np.float32)
        r = np.full((1, g * g, 4 * (REG_MAX + 1)), -20.0, np.float32)
        r[..., 0::REG_MAX + 1] = 20.0  # distance 0 everywhere
        cls.append(c), reg.append(r)
    r0 = reg[0][0, hot].reshape(4, REG_MAX + 1)
    r0[:] = -20.0
    for side, d in enumerate((2, 3, 4, 5)):
        r0[side, d] = 20.0
    reg[0][0, hot] = r0.reshape(-1)
    cls[0][0, hot, 3] = 0.9
    return cls + reg


def test_decode_places_box_from_distances():
    size, g = 64, 8
    hot = 2 * g + 5  # x = 5, y = 2 on the stride-8 grid; anchor (5.5, 2.5) cells
    boxes, scores = decode(_raw(size, 40, hot), size)
    np.testing.assert_allclose(boxes[hot], np.array([3.5, -0.5, 9.5, 7.5]) * 8, atol=1e-3)
    (c, s, b), = multiclass_nms(boxes, scores)
    assert (c, round(s, 3)) == (3, 0.9)


def test_nms_suppresses_same_class_keeps_other_class():
    boxes = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [0, 0, 10, 10]], np.float32)
    scores = np.zeros((3, 2), np.float32)
    scores[0, 0], scores[1, 0], scores[2, 1] = 0.9, 0.8, 0.5
    assert [(c, round(s, 1)) for c, s, _ in multiclass_nms(boxes, scores)] == [(0, 0.9), (1, 0.5)]


def test_model_json_classes_match_catalog():
    m = json.loads((APP / "src/warnings/model.json").read_text())
    ids = [s.id for s in load_catalog(HERE / "classes.yaml")]
    assert m["classes"] == ids and set(m["thresholds"]) == set(ids)


@pytest.mark.skipif(not (HERE / "export/wl-d.onnx").exists(), reason="run tools/check_onnx.py after export")
def test_onnx_runs_at_every_policy_size():
    import onnxruntime as ort
    s = ort.InferenceSession(str(HERE / "export/wl-d.onnx"))
    m = json.loads((APP / "src/warnings/model.json").read_text())
    for size in m["sizes"] + [m["crops"]["size"], m["zoom_out"]["size"]]:
        outs = s.run(None, {"image": np.zeros((1, 3, size, size), np.float32)})
        assert outs[0].shape[-1] == 40 and outs[4].shape[-1] == 4 * (REG_MAX + 1)
