# mkcrops.py SRC_ROOT SPLIT OUT_ROOT [K]: crops around colour blobs -> OUT_ROOT/v1/images/SPLIT + COCO json + crops_SPLIT.json map
import json, sys, cv2
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blobs import blobs
src, sp, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) / "v1"; K = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
g = json.loads((src / f"labels/{sp}/annotations.json").read_text())
(out / "images" / sp).mkdir(parents=True, exist_ok=True); (out / "labels" / sp).mkdir(parents=True, exist_ok=True)
images, cmap = [], {}
for im in g["images"]:
    img = cv2.imread(str(src / f"images/{sp}" / im["file_name"])); H, W = img.shape[:2]
    bl = sorted(blobs(img), key=lambda b: -(b[2]-b[0])*(b[3]-b[1]))[:80]
    made = []
    for b in bl:
        cx, cy, s = (b[0]+b[2])/2, (b[1]+b[3])/2, max(b[2]-b[0], b[3]-b[1])
        if any(c[0]+0.2*(c[2]-c[0]) <= cx <= c[2]-0.2*(c[2]-c[0]) and c[1]+0.2*(c[3]-c[1]) <= cy <= c[3]-0.2*(c[3]-c[1]) and (c[2]-c[0]) <= 8*s for c in made):
            continue
        side = max(K*s, 48); x0, y0 = int(max(0, cx-side/2)), int(max(0, cy-side/2)); x1, y1 = int(min(W, cx+side/2)), int(min(H, cy+side/2))
        if x1-x0 < 8 or y1-y0 < 8: continue
        made.append((x0, y0, x1, y1))
        cid = len(images) + 1; fn = f"c{cid:07d}.jpg"
        cv2.imwrite(str(out / "images" / sp / fn), img[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 95])
        images.append({"id": cid, "file_name": fn, "width": x1-x0, "height": y1-y0})
        cmap[cid] = {"image_id": im["id"], "off": [x0, y0], "blobs": bl}
(out / "labels" / sp / "annotations.json").write_text(json.dumps({"images": images, "annotations": [], "categories": g["categories"]}))
(out / f"crops_{sp}.json").write_text(json.dumps(cmap)); print(sp, len(g["images"]), "images ->", len(images), "crops")
