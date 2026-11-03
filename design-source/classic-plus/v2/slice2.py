"""Slice v2 kie sheets. Objects -> black-ink alpha PNGs (unmultiplied over paper).
Cars sheet -> paper-normalised tiles. Hero car -> alpha cut-out with soft shadow."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import os
os.makedirs('objects', exist_ok=True); os.makedirs('cars', exist_ok=True)
PAPER = np.array([243, 241, 236], float)

def bg_of(a):
    c = np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3), a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)])
    return np.median(c, 0)

def ink(cell, bg):
    # pixel = a*C + (1-a)*bg ; take C = near-black graphite (22,22,24)
    C = np.array([22, 22, 24], float)
    a = ((bg - cell) / (bg - C)).mean(2)
    a = np.clip(a, 0, 1)
    a[a < 0.025] = 0
    out = np.zeros(cell.shape[:2] + (4,), np.uint8)
    # recover colour where a>0 so highlights keep their grey
    col = np.where(a[..., None] > 0.02, (cell - (1 - a[..., None]) * bg) / np.maximum(a[..., None], 1e-3), 0)
    out[..., :3] = np.clip(col, 0, 255); out[..., 3] = (a * 255).astype(np.uint8)
    return out

def crop_alpha(rgba, pad=24, size=512):
    ys, xs = np.where(rgba[..., 3] > 8)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    s = max(y1 - y0, x1 - x0) + 2 * pad
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    canvas = np.zeros((s, s, 4), np.uint8)
    sy, sx = cy - s // 2, cx - s // 2
    H, W = rgba.shape[:2]
    for yy in range(s):
        pass
    ty0, tx0 = max(0, sy), max(0, sx); ty1, tx1 = min(H, sy + s), min(W, sx + s)
    canvas[ty0 - sy:ty1 - sy, tx0 - sx:tx1 - sx] = rgba[ty0:ty1, tx0:tx1]
    return Image.fromarray(canvas).resize((size, size), Image.LANCZOS)

def sheet(path, names, rows, cols):
    a = np.asarray(Image.open(path).convert('RGB'), float); bg = bg_of(a)
    H, W = a.shape[:2]
    for i, n in enumerate(names):
        if not n: continue
        r, c = divmod(i, cols)
        cell = a[r * H // rows:(r + 1) * H // rows, c * W // cols:(c + 1) * W // cols]
        crop_alpha(ink(cell, bg)).save(f'objects/{n}.png')

sheet('objects-sheet.png', ['oil', 'tire', 'brake', 'filter', 'battery', 'wiper', None, 'key', 'inspection'], 3, 3)
sheet('objects2-sheet.png', ['fuel', 'odometer', 'documents', 'sparkplug', 'coolant', 'wrench', 'pressure', 'brakefluid', None], 3, 3)

# cars sheet -> paper-normalised tiles, 3:2 crop around car
a = np.asarray(Image.open('cars-sheet2.png').convert('RGB'), float); bg = bg_of(a)
a = np.clip(a * (PAPER / bg), 0, 255)
H, W = a.shape[:2]
for i, n in enumerate(['sedan', 'suv', 'hatchback', 'pickup', 'minivan', 'coupe']):
    r, c = divmod(i, 3)
    cell = a[r * H // 2:(r + 1) * H // 2, c * W // 3:(c + 1) * W // 3]
    d = np.abs(cell - PAPER).sum(2) > 30
    d[:, :12] = 0; d[:, -12:] = 0; d[:12] = 0; d[-12:] = 0
    ys, xs = np.where(d); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    w = int((x1 - x0) * 1.04); h = int(w * 0.62); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 + 10
    img = Image.fromarray(cell.astype(np.uint8)).crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))
    img.resize((600, 400), Image.LANCZOS).save(f'cars/{n}.png')

# hero car cut-out: car mask by colour distance flood from border; shadow by unmultiply
a = np.asarray(Image.open('car-hero.png').convert('RGB'), float); bg = bg_of(a)
d = np.abs(a - bg).max(2)
fg = d > 22
fg = nd.binary_closing(fg, iterations=4); fg = nd.binary_fill_holes(fg); fg = nd.binary_opening(fg, iterations=2)
lab, n = nd.label(fg); sizes = nd.sum(fg, lab, range(1, n + 1)); fg = lab == (np.argmax(sizes) + 1)
fg = nd.binary_fill_holes(fg)
lum = a.mean(2); sat = a.max(2) - a.min(2)
ground = (lum > 128) & (sat < 18)
ys_, xs_ = np.where(fg); ycut = ys_.min() + int((ys_.max() - ys_.min()) * 0.55)
g2 = ground.copy(); g2[:ycut] = False
fg = fg & ~g2
fg = nd.binary_opening(fg, iterations=2)
lab, n = nd.label(fg); sizes = nd.sum(fg, lab, range(1, n + 1)); fg = lab == (np.argmax(sizes) + 1)
soft = nd.gaussian_filter(fg.astype(float), 1.2)
shadow = np.clip(((bg - a) / bg).mean(2) * 1.6, 0, 0.55)
alpha = np.maximum(soft, shadow * (1 - soft))
rgb = np.where(soft[..., None] > 0.01, a, 0)
G = np.zeros_like(fg); G[ycut:] = True
G &= (lum > 120) & (sat < 20) & ~nd.binary_erosion(fg, iterations=5)
alpha = np.where(G, shadow, alpha)
col = np.where((soft[..., None] > 0.02) & ~G[..., None], a, np.zeros_like(a))
out = np.dstack([col, alpha * 255]).astype(np.uint8)
ys, xs = np.where(alpha > 0.03); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
img = Image.fromarray(out).crop((x0 - 10, y0 - 10, x1 + 10, y1 + 10))
img.thumbnail((1400, 1400), Image.LANCZOS); img.save('cars/hero-suv-blue.png')
print('ok', img.size)
