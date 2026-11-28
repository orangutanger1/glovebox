"""Round 4: cache every view's raw predictions (before fusion) for the labelled sets, so post-processing variants
can be scored without re-running the detectors. Usage: python -I tools/round4/cache_views.py <model_dir> <out.pkl>"""
import json, pickle, sys
from pathlib import Path
import cv2
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wl.policy import Policy

ROOT = Path(__file__).resolve().parents[2]
SETS = {"test": ROOT / "data/v1", "check2": ROOT / "data/check2/v1", "check3": ROOT / "data/check3/v1"}

def main(model_dir, out):
    pol = Policy(Path(model_dir))
    res = {}
    for name, d in SETS.items():
        gts = json.loads((d / "labels/test/annotations.json").read_text())
        res[name] = {"gts": gts, "views": {}}
        for im in gts["images"]:
            img = cv2.imread(str(d / "images/test" / im["file_name"]))
            res[name]["views"][im["id"]] = pol.views(img)
        print(name, len(gts["images"]), flush=True)
    pickle.dump(res, open(out, "wb"))

if __name__ == "__main__":
    main(*sys.argv[1:])
