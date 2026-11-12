import json, sys, os
from pathlib import Path
here=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(here))
from wl.evaluate import thresholds, evaluate, subset, harvested_ids
from wl.postprocess import merge, red_priority
from wl.catalog import load_catalog
cat=load_catalog(here/"classes.yaml"); red={s.id for s in cat if s.severity=="stop"}
vg=json.loads((here/"data/v1/labels/val/annotations.json").read_text()); import os; tg=json.loads(Path(os.environ.get("TESTGT", here/"data/v1/labels/test/annotations.json")).read_text())
ld=lambda fs: red_priority(merge(*[json.loads(Path(f).read_text()) for f in fs.split(",")]), cat)
vp, tp = ld(sys.argv[2]), ld(sys.argv[3])
hg, hp = subset(tg, tp, harvested_ids(tg)); nimg=len(hg["images"])
for rmp in [0.8,0.6,0.5,0.4]:
    th=thresholds(vp, vg, cat, red_min_precision=rmp)
    for nm,(g,p) in {"val":(vg,vp),"harv":(hg,hp)}.items():
        m=evaluate(p,g,cat,thr=th); fp=sum(v["fp"] for k,v in m["per_class"].items() if k in red)
        print(f"rmp {rmp} {nm:5s} red_recall {m['red_recall']:.3f}  red FP {fp:4d}  per image {fp/len(g['images']):.2f}")
