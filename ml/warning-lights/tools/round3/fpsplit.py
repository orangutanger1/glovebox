# fpsplit.py VALPRED TESTPRED GT : red false alarms split into colour-question cards vs wrong stop verdicts, per harvested photo
import json, sys, collections
sys.path.insert(0, ".")
from wl.evaluate import _iou, thresholds
from wl.postprocess import red_priority
from wl.catalog import load_catalog
cat = load_catalog("classes.yaml"); n = [s.id for s in cat]; red = {i for i, s in enumerate(cat) if s.severity == "stop"}
cd = {i for i, s in enumerate(cat) if s.colour_decides}
vg = json.load(open("data/v1/labels/val/annotations.json")); th = thresholds(red_priority(json.load(open(sys.argv[1])), cat), vg, cat)
g = json.load(open(sys.argv[3])); P = red_priority(json.load(open(sys.argv[2])), cat); ims = {i["id"]: i for i in g["images"]}
harv = {i for i, m in ims.items() if not m["file_name"].startswith("rf-")}
A = collections.defaultdict(list); I = collections.defaultdict(list)
for a in g["annotations"]: A[a["image_id"]].append(a)
for r in g.get("ignore_regions", []): I[r["image_id"]].append(r["bbox"])
kept = [p for p in P if p["category_id"] in red and p["score"] >= th[n[p["category_id"]]] and p["image_id"] in harv]
c = collections.Counter(); seen = []
for p in sorted(kept, key=lambda p: -p["score"]):
    if any(_iou(p["bbox"], b) >= .3 for b in I[p["image_id"]]): continue
    if any(a["red"] and _iou(p["bbox"], a["bbox"]) >= .3 for a in A[p["image_id"]]): continue  # on a real red lamp: right answer to stop/go
    if any(q["image_id"] == p["image_id"] and _iou(q["bbox"], p["bbox"]) >= .3 for q in seen): continue  # same false spot, one card
    seen.append(p); c["colour question" if p["category_id"] in cd else "wrong STOP"] += 1
print({k: f"{v} ({v/len(harv):.2f}/photo)" for k, v in c.items()}, "photos", len(harv))
