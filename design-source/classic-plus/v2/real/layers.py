"""Split a grey car render + magenta paint mask into 3 layers that plain React Native can tint
(<Image tintColor> keeps alpha, replaces colour):
  base.png  – the car with the painted panels black (everything that is not paint, untouched)
  shade.png – white, alpha = paint mask x shading  -> tinted to the paint colour at runtime
  gloss.png – white, alpha = paint mask x clear-coat highlight -> opacity per paint
usage: layers.py base.png mask.png outdir [width]"""
import sys, os, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
src, maskf, out = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1200
os.makedirs(out, exist_ok=True)
im = Image.open(src).convert('RGB'); g = np.asarray(im, float) / 255
m = np.asarray(Image.open(maskf).convert('RGB').resize(im.size), float)
mag = nd.binary_opening((m[..., 0] > 150) & (m[..., 2] > 150) & (m[..., 1] < 110), iterations=2)
lin = g ** 2.2; L = lin @ [0.2126, 0.7152, 0.0722]
paint = mag & ((g.max(2) - g.min(2)) < 0.12) & (g.mean(2) > 0.16)
a = nd.gaussian_filter(paint.astype(float), 1.2)
ref = np.median(L[paint])
logL = cv2.bilateralFilter(np.log(np.maximum(L, 1e-4)).astype(np.float32), d=0, sigmaColor=0.35, sigmaSpace=6)
S = np.exp(logL) / ref
shade = (np.clip(S, 0, 1) ** 1.35) ** (1 / 2.2)            # sRGB multiplier for the paint colour
gloss = np.clip((S - 1) / 2.2, 0, 1) ** 1.4
base = g * (1 - a[..., None])                               # paint area -> black
def save(arr, name, rgba=False):
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA' if rgba else 'RGB')
    img = img.resize((W, round(W * im.size[1] / im.size[0])), Image.LANCZOS); img.save(f'{out}/{name}', optimize=True)
save(base, 'base.png')
white = np.ones(g.shape[:2] + (3,))
save(np.dstack([white, a * shade]), 'shade.png', True)
save(np.dstack([white, a * gloss]), 'gloss.png', True)
for f in os.listdir(out): print(f, os.path.getsize(f'{out}/{f}') // 1024, 'KB')
