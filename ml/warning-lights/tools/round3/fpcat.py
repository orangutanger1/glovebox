# fpcat.py VALPRED TESTPRED GT [crops.jpg]: red FPs of a policy, categorised; optional crop sheet
import json, sys, collections, cv2, numpy as np
sys.path.insert(0, ".")
from wl.evaluate import _iou, thresholds
from wl.postprocess import red_priority
from wl.catalog import load_catalog
cat = load_catalog("classes.yaml"); n = [s.id for s in cat]; red = {i for i, s in enumerate(cat) if s.severity == "stop"}
vg = json.load(open("data/v1/labels/val/annotations.json")); V = red_priority(json.load(open(sys.argv[1])), cat); th = thresholds(V, vg, cat)
g = json.load(open(sys.argv[3])); P = red_priority(json.load(open(sys.argv[2])), cat)
A = collections.defaultdict(list); I = collections.defaultdict(list); ims = {i["id"]: i for i in g["images"]}
for a in g["annotations"]: A[a["image_id"]].append(a)
for r in g.get("ignore_regions", []): I[r["image_id"]].append(r["bbox"])
harv = {i for i, m in ims.items() if not m["file_name"].startswith("rf-")}
kept = [p for p in P if p["category_id"] in red and p["score"] >= th[n[p["category_id"]]] and p["image_id"] in harv]
c = collections.Counter(); ex = []
for p in kept:
    ov = [a for a in A[p["image_id"]] if _iou(p["bbox"], a["bbox"]) >= .3]
    if any(a["category_id"] == p["category_id"] and _iou(p["bbox"], a["bbox"]) >= .5 for a in ov): continue
    # duplicate of a kept red pred of another class on same spot?
    dup = any(q is not p and q["image_id"] == p["image_id"] and q["score"] > p["score"] and _iou(q["bbox"], p["bbox"]) >= .3 for q in kept)
    if any(_iou(p["bbox"], b) >= .3 for b in I[p["image_id"]]): k = "ignore region"
    elif dup: k = "2nd red class on same spot"
    elif ov and ov[0]["red"]: k = "red lamp, wrong red class"
    elif ov: k = "non-red lamp called red"
    else: k = "unlabelled spot"
    c[k] += 1; ex.append((k, p))
print(dict(c), "photos", len(harv))
if len(sys.argv) > 4:
    root = sys.argv[3].split("/labels/")[0]; tiles = []; ex = [e for e in ex if e[0] != "ignore region"]
    for k, p in ex[:60]:
        im = cv2.imread(f"{root}/images/test/{ims[p['image_id']]['file_name']}"); x, y, w, h = map(int, p["bbox"]); m = max(w, h, 10)
        t = im[max(0, y-m):y+h+m, max(0, x-m):x+w+m]; t = cv2.resize(t, (160, 160)); cv2.putText(t, f"{n[p['category_id']][:10]} {p['score']:.2f}", (2, 12), 0, .4, (0, 255, 255), 1); tiles.append(t)
    while len(tiles) % 8: tiles.append(np.zeros((160, 160, 3), np.uint8))
    cv2.imwrite(sys.argv[4], np.vstack([np.hstack(tiles[i:i+8]) for i in range(0, len(tiles), 8)]))
