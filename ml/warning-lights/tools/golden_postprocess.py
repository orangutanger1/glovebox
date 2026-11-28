"""Golden cases for the app's post-processing port (src/warnings/postprocess.ts must reproduce them).

    .venv/bin/python -I tools/golden_postprocess.py   # -> ../../tests/fixtures/warnings-postprocess.json
Random but seeded: fusion of several views, red_priority, crop windows and uncrop, all from the Python code the
gate was measured with.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from wl.catalog import load_catalog  # noqa: E402
from wl.fusion import fuse  # noqa: E402
from wl.postprocess import lamps as group_lamps, red_priority  # noqa: E402
from wl.proposals import crop_windows, uncrop  # noqa: E402

rng = random.Random(7)
cat = load_catalog(HERE / "classes.yaml")
ncls = len(cat)


def box(cx=None, cy=None, s=None):
    s = s or rng.uniform(8, 60)
    cx = cx if cx is not None else rng.uniform(0, 600)
    cy = cy if cy is not None else rng.uniform(0, 400)
    return [round(cx - s / 2 + rng.uniform(-3, 3), 2), round(cy - s / 2 + rng.uniform(-3, 3), 2),
            round(s * rng.uniform(0.8, 1.2), 2), round(s * rng.uniform(0.8, 1.2), 2)]


cases = {"fuse": [], "red_priority": [], "lamps": [], "crop_windows": [], "uncrop": []}
for _ in range(25):
    lamps = [(rng.uniform(50, 550), rng.uniform(50, 350), rng.uniform(10, 50), rng.randrange(ncls)) for _ in range(4)]
    views = []
    for _v in range(rng.randint(2, 6)):
        ps = []
        for cx, cy, s, c in lamps:
            if rng.random() < 0.75:
                ps.append({"image_id": 1, "category_id": c if rng.random() < 0.8 else rng.randrange(ncls),
                           "bbox": box(cx, cy, s), "score": round(rng.uniform(0.02, 0.98), 4)})
        for _f in range(rng.randint(0, 3)):
            ps.append({"image_id": 1, "category_id": rng.randrange(ncls), "bbox": box(), "score": round(rng.uniform(0.02, 0.6), 4)})
        views.append(ps)
    w = [round(rng.choice([1.0, 1.0, 2.0, 0.5]), 2) for _ in views]
    cases["fuse"].append({"views": views, "weights": w, "out": fuse(views, w)})
    flat = [p for v in views for p in v]
    cases["red_priority"].append({"preds": flat, "out": red_priority(flat, cat)})
    cases["lamps"].append({"preds": cases["fuse"][-1]["out"], "out": group_lamps(cases["fuse"][-1]["out"])})
    blobs = [tuple(round(x, 2) for x in (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)) for cx, cy, s, _ in lamps]
    blobs += [(b[0] + 2, b[1] + 2, b[0] + 6, b[1] + 6) for b in blobs[:1]]
    wins = crop_windows(blobs, 600, 400)
    cases["crop_windows"].append({"blobs": blobs, "width": 600, "height": 400, "out": wins})
    win = wins[0]
    local = [{"image_id": 1, "category_id": rng.randrange(ncls), "score": 0.5,
              "bbox": [round(rng.uniform(0, win[2] - win[0]), 2), round(rng.uniform(0, win[3] - win[1]), 2), 12.0, 12.0]}
             for _ in range(6)]
    cases["uncrop"].append({"preds": local, "window": win, "blobs": blobs, "out": uncrop(local, win, blobs)})
out = HERE.parents[1] / "tests" / "fixtures" / "warnings-postprocess.json"
out.write_text(json.dumps(cases), encoding="utf-8")
print(out, {k: len(v) for k, v in cases.items()})
