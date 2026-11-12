# map predictions made on a zoomed-out copy back to original image coords; drop boxes mostly outside the original
import json, sys
from pathlib import Path
here = Path(sys.argv[1]).resolve(); zoroot, sp, pin, pout, src = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
off = json.loads((here/zoroot/"v1"/f"offsets_{sp}.json").read_text())
size = {i["id"]: (i["width"], i["height"]) for i in json.loads((here/src/f"labels/{sp}/annotations.json").read_text())["images"]}
out = []
for p in json.loads(Path(pin).read_text()):
    x0, y0 = off[str(p["image_id"])]; w, h = size[p["image_id"]]
    x, y, bw, bh = p["bbox"]; x -= x0; y -= y0
    ix = max(0, min(x+bw, w) - max(x, 0)); iy = max(0, min(y+bh, h) - max(y, 0))
    if bw*bh <= 0 or ix*iy < 0.5*bw*bh: continue
    nx, ny = max(x, 0), max(y, 0); out.append({**p, "bbox": [nx, ny, min(x+bw, w)-nx, min(y+bh, h)-ny]})
Path(pout).write_text(json.dumps(out)); print(len(out))
