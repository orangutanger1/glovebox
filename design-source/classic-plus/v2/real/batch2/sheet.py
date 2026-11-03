"""Check sheets: render | real Wikimedia photo, 5 cars per sheet -> check/sheetN.png. usage: sheet.py [id ...]"""
import sys, list as L
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
ids = sys.argv[1:] or [c[0] for c in L.CARS]; cars = {c[0]: c for c in L.CARS}
rows = []
for i in ids:
    r = Image.new('RGB', (1500, 430), 'white'); d = ImageDraw.Draw(r)
    for k, p in enumerate([f'renders/{i}.png', f'refs/{i}.jpg']):
        im = Image.open(p).convert('RGB'); im.thumbnail((740, 390)); r.paste(im, (k * 755, 36))
    d.text((8, 6), f'{i} — {cars[i][6]}', fill='black', font=F); rows.append(r)
for k in range(0, len(rows), 5):
    s = Image.new('RGB', (1500, 430 * len(rows[k:k + 5])), 'white')
    for j, r in enumerate(rows[k:k + 5]): s.paste(r, (0, 430 * j))
    s.save(f'check/sheet{k // 5 + 1}.png')
print('sheets', (len(rows) + 4) // 5)
