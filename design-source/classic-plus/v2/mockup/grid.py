import sys, os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]; ns = sys.argv[2:]
ims = [Image.open(os.path.join(H, 'out', n + '.png')).convert('RGB').resize((390, 844)) for n in ns]
g = Image.new('RGB', (len(ims) * 410 - 20, 844), '#888')
for i, im in enumerate(ims): g.paste(im, (i * 410, 0))
g.save(out)
