"""No longer used by the app (2026-11-28: Core ML only; the JS blobs/pixels code, its fixtures and assets/models/ are
removed). Kept for reference.

Golden cases for the app's red-blob proposals (src/warnings/blobs.ts must reproduce wl.proposals.red_blobs).

    .venv/bin/python -I tools/golden_blobs.py   # -> ../../tests/fixtures/warnings-blobs.json
Crops of real test photos (small enough that red_blobs does not resize) plus a synthetic panel; pixels stored
as base64 RGB so both sides read identical bytes.
"""
import base64
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from wl.proposals import red_blobs  # noqa: E402

CROPS = [("data/check3/v1/images/test/c88dac22ae.jpg", 100, 330, 300, 480),
         ("data/check3/v1/images/test/6108bcbcb8.jpg", 200, 30, 420, 180),
         ("data/check3/v1/images/test/1bf658f9c7.jpg", 440, 120, 640, 260),
         ("data/check2/v1/images/test/64815cda00.jpg", 1260, 600, 1460, 740)]
cases = []
for path, x0, y0, x1, y1 in CROPS:
    bgr = np.ascontiguousarray(cv2.imread(str(HERE / path))[y0:y1, x0:x1])
    cases.append((Path(path).stem, bgr))
syn = np.full((150, 200, 3), 25, np.uint8)
syn[60:80, 90:110] = (20, 20, 240)
syn[40:50, 20:30] = (40, 220, 40)
syn[100:104, 150:154] = (20, 20, 240)  # too small
cases.append(("synthetic", syn))
out = []
for name, bgr in cases:
    h, w = bgr.shape[:2]
    rgb = bgr[:, :, ::-1].tobytes()
    out.append({"name": name, "width": w, "height": h, "rgb": base64.b64encode(rgb).decode(),
                "blobs": [[float(v) for v in b] for b in red_blobs(bgr)]})
dst = HERE.parents[1] / "tests" / "fixtures" / "warnings-blobs.json"
dst.write_text(json.dumps(out), encoding="utf-8")
print(dst, [(c["name"], len(c["blobs"])) for c in out], dst.stat().st_size // 1024, "KB")
