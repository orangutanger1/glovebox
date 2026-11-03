"""One-call pipeline. The car is rendered once in a glossy green key paint; a soft chroma key
(green-screen style) gives the paint amount per pixel, so no second kie call is needed for a mask.
Clear-coat highlights and glass reflections stay as they were (despilled to neutral), which is
physically right: a reflection is white whatever the paint.
usage: recolour_key.py base.png outdir"""
import sys, os, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
g = np.asarray(Image.open(src).convert('RGB'), float) / 255
r, gr, b = g[..., 0], g[..., 1], g[..., 2]
spill = gr - np.maximum(r, b)                       # how green a pixel is
core = spill > np.percentile(spill[spill > 0.08], 50) if (spill > 0.08).any() else spill > 0.2
k = np.median(spill[core])                          # spill of solid key paint
alpha = np.clip(spill / k, 0, 1)
alpha[spill < 0.025] = 0
lab, n = nd.label(alpha > 0.3); sz = nd.sum(alpha > 0.3, lab, range(1, n + 1))
keep = np.isin(lab, 1 + np.where(sz > (alpha > 0.3).sum() * 0.002)[0])
alpha *= nd.binary_dilation(keep, iterations=4)     # drop green specks away from the body
alpha = cv2.bilateralFilter(alpha.astype(np.float32), d=0, sigmaColor=0.25, sigmaSpace=3)
t = np.clip((alpha - 0.12) / 0.6, 0, 1); alpha = t * t * (3 - 2 * t)   # smoothstep: solid body -> 1, highlights partial
alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 0.6)
desp = g.copy(); desp[..., 1] = np.minimum(gr, np.maximum(r, b) + 0.005)   # remove the green cast
lin_d = desp ** 2.2
V = (g ** 2.2)[..., 1]                              # shading = brightness of the green channel
ref = np.median(V[core])
S = cv2.bilateralFilter(np.log(np.maximum(V, 1e-4)).astype(np.float32), d=0, sigmaColor=0.3, sigmaSpace=4)
S = np.exp(S) / ref
PAINTS = {'soul-red-crystal': ('#8E1219', .55), 'machine-gray': ('#55595C', .45), 'deep-crystal-blue': ('#121A2E', .35),
          'snowflake-white': ('#E6E5E0', .10), 'jet-black': ('#101113', .2), 'zircon-sand': ('#8A8970', .3)}
ONLY = os.environ.get('ONLY')
if ONLY: PAINTS = {k: v for k, v in PAINTS.items() if k in ONLY.split(',')}
hx = lambda h: (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2
for name, (h, flake) in PAINTS.items():
    c = hx(h); sh = np.clip(S, 0, 1) ** (1 + flake)
    body = np.clip(c * sh[..., None], 0, 1)
    hi = (np.clip((S - 1) / 1.4, 0, 1) ** 1.3)[..., None]          # clear-coat highlight, white on any paint
    body = body + (1 - body) * hi * 0.75
    # the non-key part of a mixed pixel (highlight, reflection) is what the despilled pixel holds beyond the paint
    o = body * alpha[..., None] + lin_d * (1 - alpha[..., None])
    Image.fromarray((np.clip(o, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(f'{out}/{name}.png')
Image.fromarray((alpha * 255).astype(np.uint8)).save(f'{out}/_mask.png')
print('key', round(k, 3), 'paint frac', round((alpha > .5).mean(), 3))
