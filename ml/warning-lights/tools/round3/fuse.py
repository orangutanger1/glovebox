# fuse.py OUT MODE W f1,f2,...  : cluster same-class boxes across views (IoU>=0.55), score = fused over views
# MODE mean: sum(best per view)/V ; MODE top2: mean of 2 best views ; W: weight of files with "_cr_" in name
import json, sys, collections
sys.path.insert(0, ".")
from wl.evaluate import _iou
out, mode, W, files = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4].split(",")
wts = [W if "_cr_" in f else 1.0 for f in files]; V = sum(wts)
by = collections.defaultdict(list)
for v, f in enumerate(files):
    for p in json.load(open(f)):
        if p["score"] >= 0.05: by[(p["image_id"], p["category_id"])].append((p["score"], v, p["bbox"]))
res = []
for (iid, cid), ps in by.items():
    ps.sort(key=lambda t: -t[0]); cl = []
    for s, v, b in ps:
        for c in cl:
            if _iou(b, c["box"]) >= 0.55:
                c["v"][v] = max(c["v"].get(v, 0), s); break
        else: cl.append({"box": b, "v": {v: s}})
    for c in cl:
        sc = sorted((s * wts[v] for v, s in c["v"].items()), reverse=True)
        f = sum(sc) / V if mode == "mean" else sum(sc[:2]) / 2 if mode == "top2" else sum(sc[:3]) / 3
        res.append({"image_id": iid, "category_id": cid, "bbox": c["box"], "score": f})
json.dump(res, open(out, "w")); print(out.split("/")[-1], len(res))
