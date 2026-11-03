import sys, os
from rembg import remove, new_session
from PIL import Image
s = new_session(sys.argv[3] if len(sys.argv) > 3 else 'isnet-general-use')
src, out = sys.argv[1], sys.argv[2]
for f in sorted(os.listdir(src)):
    if not f.endswith('.png'): continue
    if os.path.exists(f'{out}/{f}'): continue
    m = remove(Image.open(f'{src}/{f}').convert('RGB'), session=s, only_mask=True, post_process_mask=False)
    m.save(f'{out}/{f}')
    print(f, flush=True)
