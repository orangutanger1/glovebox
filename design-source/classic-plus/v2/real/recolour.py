"""Recolour a grey studio car render into real paints, using a magenta paint mask from a kie edit pass.
usage: recolour.py base.png mask.png outdir  (paints from PAINTS below)"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
base, maskf, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
g = np.asarray(Image.open(base).convert('RGB'), float) / 255
m = np.asarray(Image.open(maskf).convert('RGB').resize(Image.open(base).size), float)
mag = (m[..., 0] > 150) & (m[..., 2] > 150) & (m[..., 1] < 110)
mag = nd.binary_opening(mag, iterations=2)
lin = g ** 2.2
L = lin @ [0.2126, 0.7152, 0.0722]
sat = g.max(2) - g.min(2)
# paint = masked, near-neutral, not deep-black trim
paint = mag & (sat < 0.12) & (g.mean(2) > 0.16)
a = nd.gaussian_filter(paint.astype(float), 1.2)
ref = np.median(L[paint])
import cv2
# smooth render noise but keep panel edges: bilateral on log-luminance
logL = np.log(np.maximum(L, 1e-4)).astype(np.float32)
logL = cv2.bilateralFilter(logL, d=0, sigmaColor=0.35, sigmaSpace=6)
S = np.exp(logL) / ref               # shading relative to mid paint
# (name, base sRGB hex, metallic flake strength, clearcoat highlight)
PAINTS = {
 'soul-red-crystal':   ('#8E1219', 0.55, 1.0),
 'machine-gray':       ('#55595C', 0.45, 1.0),
 'deep-crystal-blue':  ('#121A2E', 0.35, 1.0),
 'snowflake-white':    ('#E6E5E0', 0.10, 0.6),
 'jet-black':          ('#101113', 0.20, 1.0),
 'polymetal-gray':     ('#7A8186', 0.15, 0.9),
 'sonic-silver':       ('#A3A6A8', 0.40, 0.8),
 'platinum-quartz':    ('#B3AA9D', 0.35, 0.8),
 'zircon-sand':        ('#8A8970', 0.30, 0.9),
}
def hx(h): return (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2
for name, (h, flake, coat) in PAINTS.items():
    c = hx(h)
    # body: colour scaled by shading, flake exaggerates contrast for metallics
    sh = np.clip(S, 0, 1) ** (1 + flake)
    body = c * sh[..., None]
    # highlights above mid paint go toward white (clear coat), stronger on dark paints
    hi = (np.clip((S - 1) / 2.2, 0, 1) ** 1.4)[..., None] * coat
    body = body + (1 - body) * hi * (0.55 + 0.45 * (1 - c.mean()))
    o = lin * (1 - a[..., None]) + body * a[..., None]
    Image.fromarray((np.clip(o, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(f'{out}/{name}.png')
print('ok', len(PAINTS))
