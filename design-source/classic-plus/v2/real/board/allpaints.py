"""Every paint of every model (batch 1 + 2) as tinted cut-outs -> allpaints-N.jpg (25 cars each, by make).
Also next40.jpg: batch 2 grid, one colourful paint each."""
import os, sys, json, importlib.util as u
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
R = os.path.dirname(os.path.abspath(__file__)) + '/..'
sys.path.insert(0, R); import carlayers as C
def load(n, p):
    s = u.spec_from_file_location(n, p); m = u.module_from_spec(s); s.loader.exec_module(m); return m
L1, L2 = load('l1', f'{R}/batch1/list.py'), load('l2', f'{R}/batch2/list.py')
CARS = [(c, 'batch1') for c in L1.CARS] + [(c, 'batch2') for c in L2.CARS]
P = json.load(open(f'{R}/paints.json'))
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
S = 1.5; W = int(1768 * S); PER = 12; TW = W // PER; CH = int(TW * 0.62); NH = int(44 * S); LH = int(44 * S)
fN, fL, fS = ImageFont.truetype(FR, int(11.5 * S)), ImageFont.truetype(FB, int(17 * S)), ImageFont.truetype(FR, int(13 * S))

def small(cid, b, w):
    out = []
    for n in ('base', 'shade', 'gloss'):
        im = Image.open(f'{R}/{b}/layers/{cid}/{n}.png'); h = round(w * im.height / im.width)
        a = np.asarray(im.resize((w, h), Image.LANCZOS)) / 255
        out.append(a if n == 'base' else a[..., 3])
    return out

def tint(cid, b, hexes, w, bg):
    base, sh, gl = small(cid, b, w)
    return [Image.fromarray((np.clip(C.composite(base, sh, gl, h, bg), 0, 1) * 255).astype(np.uint8)) for h in hexes]

def wrap(d, s, f, w):
    words, lines, cur = s.split(), [], ''
    for x in words:
        t = (cur + ' ' + x).strip()
        if d.textlength(t, font=f) <= w: cur = t
        else: lines.append(cur); cur = x
    lines.append(cur); return lines[:2]

def row(args):
    (cid, make, model, y0, y1, body, label), b = args
    ids = P['models'][cid]; pal = P['makes'][make]
    tiles = tint(cid, b, [pal[p]['hex'] for p in ids], int(TW * 0.92 * 2), '#FFFFFF')
    nl = (len(ids) + PER - 1) // PER
    im = Image.new('RGB', (W, LH + nl * (CH + NH) + int(18 * S)), '#F3F1EC'); d = ImageDraw.Draw(im)
    d.text((0, int(10 * S)), f'{make} {model}', font=fL, fill='#121212')
    x = d.textlength(f'{make} {model}', font=fL) + 14 * S
    d.text((x, int(13 * S)), f'{y0}–{y1}  ·  {len(ids)} paints', font=fS, fill='#8A8986')
    for k, (p, t) in enumerate(zip(ids, tiles)):
        cx, cy = (k % PER) * TW, LH + (k // PER) * (CH + NH)
        card = Image.new('RGB', (TW - int(6 * S), CH), '#FFFFFF'); t.thumbnail((card.width - 8, CH - 8), Image.LANCZOS)
        card.paste(t, ((card.width - t.width) // 2, (CH - t.height) // 2)); im.paste(card, (cx, cy))
        for j, ln in enumerate(wrap(d, pal[p]['name'], fN, TW - 10 * S)):
            d.text((cx + 2, cy + CH + int(5 * S) + j * int(15 * S)), ln, font=fN, fill='#121212' if j == 0 else '#121212')
    return cid, im

def grid40():
    cols, cw = 5, 360; ch = 250; out = Image.new('RGB', (cols * cw, 8 * ch), '#F3F1EC'); d = ImageDraw.Draw(out)
    f1, f2 = ImageFont.truetype(FB, 17), ImageFont.truetype(FR, 13)
    for k, c in enumerate(L2.CARS):
        cid, make = c[0], c[1]; ids = P['models'][cid]
        col = [p for p in ids if not any(w in p for w in ('white', 'silver', 'pearl', 'gray', 'grey', 'black', 'nickel', 'steel'))]
        p = (col or ids)[(k * 7) % len(col or ids)]
        t = tint(cid, 'batch2', [P['makes'][make][p]['hex']], 700, '#F3F1EC')[0]; t.thumbnail((cw - 24, ch - 60), Image.LANCZOS)
        x, y = (k % cols) * cw, (k // cols) * ch
        out.paste(t, (x + (cw - t.width) // 2, y + 8 + (ch - 60 - t.height)))
        d.text((x + 16, y + ch - 46), f'{c[3]}–{c[4]} {make} {c[2]}', font=f1, fill='#121212')
        d.text((x + 16, y + ch - 24), P['makes'][make][p]['name'], font=f2, fill='#8A8986')
    out.save(f'{R}/board/next40.jpg', quality=86)

if __name__ == '__main__':
    order = sorted(CARS, key=lambda x: (x[0][1], x[0][2], x[0][3]))
    with ProcessPoolExecutor(8) as ex: rows = dict(ex.map(row, order))
    for k in range(0, 100, 25):
        rs = [rows[c[0][0]] for c in order[k:k + 25]]
        s = Image.new('RGB', (W, sum(r.height for r in rs)), '#F3F1EC'); y = 0
        for r in rs: s.paste(r, (0, y)); y += r.height
        s.save(f'{R}/board/allpaints-{k // 25 + 1}.jpg', quality=84); print(k // 25 + 1, s.size, os.path.getsize(f'{R}/board/allpaints-{k // 25 + 1}.jpg') // 1024, 'KB', order[k][0][1], '→', order[min(k + 24, 99)][0][1])
    grid40(); print('next40 ok')
