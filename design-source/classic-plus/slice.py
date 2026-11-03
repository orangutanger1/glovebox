"""Slice the kie sheets: glyphs-sheet.png -> glyphs/<name>.png (white ink, alpha from darkness, trimmed),
photos-sheet.png -> photos/<name>.jpg (split at the white gutters)."""
from PIL import Image, ImageOps
import numpy as np, os
os.makedirs('glyphs', exist_ok=True); os.makedirs('photos', exist_ok=True)
g = Image.open('glyphs-sheet.png').convert('L'); W, H = g.size
names = ['oil', 'tire', 'brake', 'filter', 'battery', 'wiper', 'coolant', 'registration', 'inspection']
for k, n in enumerate(names):
    r, c = divmod(k, 3)
    cell = g.crop((c*W//3, r*H//3, (c+1)*W//3, (r+1)*H//3))
    a = 255 - np.asarray(cell, dtype=np.int32)
    a = np.clip((a - 40) * 255 // 175, 0, 255).astype(np.uint8)   # crush paper grey to 0
    m = Image.fromarray(a); box = m.getbbox()
    m = m.crop(box); s = max(m.size) + 40
    out = Image.new('RGBA', (s, s), (255, 255, 255, 0))
    ink = Image.new('RGBA', m.size, (255, 255, 255, 255)); ink.putalpha(m)
    out.paste(ink, ((s - m.width)//2, (s - m.height)//2), ink)
    out.resize((256, 256), Image.LANCZOS).save(f'glyphs/{n}.png')
p = Image.open('photos-sheet.png').convert('L'); a = np.asarray(p)
col = a.mean(axis=0); gut = np.where(col > 245)[0]
# gutters: runs of bright columns away from edges
runs, start = [], None
for x in range(len(col)):
    if col[x] > 240 and start is None: start = x
    if col[x] <= 240 and start is not None: runs.append((start, x)); start = None
if start is not None: runs.append((start, len(col)))
cuts = [0] + [x for r in runs if r[1]-r[0] > 3 and 100 < r[0] < len(col)-100 for x in r] + [len(col)]
cuts = [0] + [r for r in cuts[1:-1]] + [len(col)]
print('cuts', cuts)
for i, n in enumerate(['fog-road', 'mountain-road', 'wet-tyre']):
    x0, x1 = cuts[2*i], cuts[2*i+1]
    p.crop((x0 + 4, 0, x1 - 4, p.height)).save(f'photos/{n}.jpg', quality=88)
