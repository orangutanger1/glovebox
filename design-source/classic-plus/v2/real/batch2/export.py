"""All renders -> app layers (layers/<id>/base|shade|gloss.png, 1200 wide) + check sheets in real paints."""
import sys, os, json
sys.path.insert(0, '..'); sys.path.insert(0, '.')
import numpy as np, carlayers as C, list as L
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
P = json.load(open('../paints.json'))
cars = {c[0]: c for c in L.CARS}

def one(cid):
    b, s, g = C.layers(f'renders/{cid}.png', f'matte/{cid}.png', 1200)
    C.save(b, s, g, f'layers/{cid}')
    # check tiles: 4 real paints (first white-ish skipped to show colour range) on dark, + 1 on paper
    pal = P['makes'][cars[cid][1]]; ids = P['models'][cid]
    col = [p for p in ids if not any(w in p for w in ('white', 'silver', 'pearl', 'gray', 'grey', 'black'))][:3]
    pick = [ids[0]] + col; pick += [p for p in reversed(ids) if p not in pick][:5 - len(pick)]
    tiles = []
    for i, p in enumerate(pick[:5]):
        bg = '#F3F1EC' if i == 4 else '#0B0B0C'
        t = C.composite(b, s, g, pal[p]['hex'], bg)
        im = Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8)); im.thumbnail((300, 190))
        c = Image.new('RGB', (300, 200), bg); c.paste(im, ((300 - im.width) // 2, 200 - im.height - 4)); tiles.append(np.asarray(c))
    return cid, np.concatenate(tiles, 1)

if __name__ == '__main__':
    ids = sys.argv[1:] or [c[0] for c in L.CARS]
    with ProcessPoolExecutor(8) as ex: rows = dict(ex.map(one, ids))
    os.makedirs('check', exist_ok=True)
    order = [i for i in ids]
    for k in range(0, len(order), 15):
        Image.fromarray(np.concatenate([rows[i] for i in order[k:k + 15]], 0)).save(f'check/paints{k // 15 + 1}.png')
    print('ok', len(rows))
