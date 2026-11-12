# uncrop.py CROP_ROOT SPLIT PRED_IN PRED_OUT: crop preds -> image coords; keep only boxes centred on a colour blob
import json, sys
from pathlib import Path
cm = json.loads((Path(sys.argv[1]) / "v1" / f"crops_{sys.argv[2]}.json").read_text()); out = []
for p in json.loads(Path(sys.argv[3]).read_text()):
    c = cm[str(p["image_id"])]; x, y, w, h = p["bbox"]; x += c["off"][0]; y += c["off"][1]; cx, cy = x+w/2, y+h/2
    if not any(b[0]-0.25*(b[2]-b[0]) <= cx <= b[2]+0.25*(b[2]-b[0]) and b[1]-0.25*(b[3]-b[1]) <= cy <= b[3]+0.25*(b[3]-b[1]) for b in c["blobs"]):
        continue
    out.append({**p, "image_id": c["image_id"], "bbox": [x, y, w, h]})
Path(sys.argv[4]).write_text(json.dumps(out)); print(len(out))
