import json, sys
from pathlib import Path
here = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(here))
from wl.evaluate import score_run
from wl.postprocess import merge, red_priority
from wl.catalog import load_catalog
cat = load_catalog(here/"classes.yaml")
import os; vg = json.loads(Path(os.environ.get("VALGT", here/"data/v1/labels/val/annotations.json")).read_text()); tg = json.loads(Path(os.environ.get("TESTGT", here/"data/v1/labels/test/annotations.json")).read_text())
name, vs, ts = sys.argv[2], sys.argv[3].split(","), sys.argv[4].split(",")
rp = len(sys.argv) > 5 and sys.argv[5] == "rp"
def load(fs):
    ps = [json.loads(Path(f).read_text()) for f in fs]
    p = merge(*ps) if len(ps) > 1 else ps[0]
    return red_priority(p, cat) if rp else p
r = score_run(load(vs), vg, load(ts), tg, cat)
t, h, v = r["test"], r["harvested"], r["val"]
print(f"{name+(' +rp' if rp else ''):32s} val mAP {v['map50']:.3f} redrec {v['red_recall']:.3f} | test mAP {t['map50']:.3f} redrec {t['red_recall']:.3f} ({t['red_found']}/{t['red_total']}) r2n {t['red_to_nonred']} | harv {h['red_recall']:.3f} r2n {h['red_to_nonred']}")
