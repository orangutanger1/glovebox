# cgate.py CROP_ROOT SPLIT IN OUT [pad]: drop red-class preds whose centre is not on a red lit blob (non-red classes untouched)
import json, sys
sys.path.insert(0, ".")
from wl.catalog import load_catalog
cat = load_catalog("classes.yaml"); red = {i for i, s in enumerate(cat) if s.severity == "stop"}
cm = json.load(open(f"{sys.argv[1]}/v1/crops_{sys.argv[2]}.json")); pad = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
bl = {}
for c in cm.values(): bl[c["image_id"]] = c["blobs"]
def on(p):
    x, y, w, h = p["bbox"]; cx, cy = x + w/2, y + h/2
    return any(b[0]-pad*(b[2]-b[0]) <= cx <= b[2]+pad*(b[2]-b[0]) and b[1]-pad*(b[3]-b[1]) <= cy <= b[3]+pad*(b[3]-b[1]) for b in bl.get(p["image_id"], []))
P = json.load(open(sys.argv[3])); out = [p for p in P if p["category_id"] not in red or on(p)]
json.dump(out, open(sys.argv[4], "w")); print(len(P), "->", len(out))
