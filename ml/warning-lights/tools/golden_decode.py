"""Golden case for the app's head decoder (src/warnings/decode.ts mirrors wl.export.decode + multiclass_nms).

    .venv/bin/python -I tools/golden_decode.py   # needs export/wl-d.onnx; -> ../../tests/fixtures/warnings-decode.json
Raw outputs of the real model on a real crop at 320 px, stored as base64 float32.
"""
import base64
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from wl.export import decode, multiclass_nms, preprocess  # noqa: E402

s = ort.InferenceSession(str(HERE / "export/wl-d.onnx"))
img = cv2.imread(str(HERE / "data/check3/v1/images/test/c88dac22ae.jpg"))[300:560, 60:380]
x, _ = preprocess(img, 320)
outs = s.run(None, {"image": x})
dets = multiclass_nms(*decode(outs, 320))
case = {"size": 320, "outputs": [{"shape": list(o.shape), "data": base64.b64encode(o.astype("<f4").tobytes()).decode()} for o in outs],
        "dets": [{"cls": c, "score": sc, "box": [float(v) for v in b]} for c, sc, b in dets]}
dst = HERE.parents[1] / "tests/fixtures/warnings-decode.json"
dst.write_text(json.dumps(case), encoding="utf-8")
print(dst, len(dets), "dets", dst.stat().st_size // 1024, "KB")
