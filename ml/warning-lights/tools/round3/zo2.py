# build data/zo<R>/v1/{images,labels}/{val,test}: each image centred on an R x canvas (fill 30), boxes shifted; offsets saved
import json, sys, cv2, numpy as np
from pathlib import Path
here = Path(sys.argv[1]).resolve(); R = float(sys.argv[2]); src = here/sys.argv[3]; out = here/sys.argv[4]/"v1"; splits = sys.argv[5].split(",")
for sp in splits:
    g = json.loads((src/f"labels/{sp}/annotations.json").read_text()); off = {}
    (out/"images"/sp).mkdir(parents=True, exist_ok=True); (out/"labels"/sp).mkdir(parents=True, exist_ok=True)
    for im in g["images"]:
        a = cv2.imread(str(src/f"images/{sp}"/im["file_name"])); h, w = a.shape[:2]
        H, W = int(h*R), int(w*R); y0, x0 = (H-h)//2, (W-w)//2
        c = np.full((H, W, 3), 30, np.uint8); c[y0:y0+h, x0:x0+w] = a
        cv2.imwrite(str(out/"images"/sp/im["file_name"]), c, [cv2.IMWRITE_JPEG_QUALITY, 95])
        off[im["id"]] = (x0, y0); im["width"], im["height"] = W, H
    for a in g["annotations"]:
        x0, y0 = off[a["image_id"]]; a["bbox"] = [a["bbox"][0]+x0, a["bbox"][1]+y0, a["bbox"][2], a["bbox"][3]]
    for k in ("ignore_regions",):
        pass
    (out/"labels"/sp/"annotations.json").write_text(json.dumps(g)); (out/f"offsets_{sp}.json").write_text(json.dumps(off))
    print(sp, len(g["images"]))
