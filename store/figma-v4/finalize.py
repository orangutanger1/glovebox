# recv/v4b/<dev>/<loc>/<skin>/0N.png -> store/screenshots-v4/<loc>/<skin>/<iphone|ipad>/0N.png (RGB, no alpha)
import os, sys
from PIL import Image
SRC = "recv/v4b"; DST = "/home/myen/glovebox/store/screenshots-v4"
SIZES = {"phone": (1284, 2778), "ipad": (2064, 2752)}
LOCS = sys.argv[1:] or "en-US en-GB en-AU en-CA de-DE fr-FR fr-CA es-ES es-MX it nl-NL pl pt-BR sv ja ko".split()
bad = []; n = 0
for dev, size in SIZES.items():
    for loc in LOCS:
        for skin in ("dark", "light"):
            for i in range(1, 6):
                p = f"{SRC}/{dev}/{loc}/{skin}/0{i}.png"
                if not os.path.exists(p): bad.append("missing " + p); continue
                im = Image.open(p)
                if im.size != size: bad.append(f"size {im.size} {p}"); continue
                if im.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", im.size, (0, 0, 0)); bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[3]); im = bg
                else: im = im.convert("RGB")
                out = f"{DST}/{loc}/{skin}/{'iphone' if dev == 'phone' else 'ipad'}/0{i}.png"
                os.makedirs(os.path.dirname(out), exist_ok=True)
                im.save(out, optimize=True); n += 1
print("wrote", n); print("\n".join(bad) or "no problems")
