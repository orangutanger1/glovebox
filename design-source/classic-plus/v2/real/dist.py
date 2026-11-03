"""Delivery copy for download-on-pick: dist/<id>/{base,shade,gloss}.webp + dist/index.json.
PNG masters in batch*/layers and body/layers stay the source. base = lossy WebP q88 (looks the same as the
PNG at 1:1 on dark); shade/gloss = WebP with lossless alpha (white RGB, all the information is in alpha)."""
import os, json, glob, shutil
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
def one(d):
    cid = os.path.basename(d); out = f'dist/{cid}'; os.makedirs(out, exist_ok=True)
    Image.open(f'{d}/base.png').save(f'{out}/base.webp', quality=88, method=6)
    for n in ('shade', 'gloss'):
        Image.open(f'{d}/{n}.png').save(f'{out}/{n}.webp', quality=90, alpha_quality=100, method=6)
    w, h = Image.open(f'{d}/base.png').size
    return cid, {'w': w, 'h': h, 'bytes': sum(os.path.getsize(f'{out}/{n}.webp') for n in ('base', 'shade', 'gloss'))}
if __name__ == '__main__':
    shutil.rmtree('dist', ignore_errors=True)
    dirs = sorted(glob.glob('batch*/layers/*')) + sorted(glob.glob('body/layers/*'))
    with ProcessPoolExecutor(8) as ex: idx = dict(ex.map(one, dirs))
    json.dump(idx, open('dist/index.json', 'w'), indent=1)
    b = [v['bytes'] for v in idx.values()]
    print(len(idx), 'sets,', sum(b) // 1024 // 1024, 'MB total, avg', sum(b) // len(b) // 1024, 'KB, max', max(b) // 1024, 'KB')
