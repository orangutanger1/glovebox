import sys, os, shutil
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__))
names = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    for n in names:
        pg.goto('file://' + os.path.join(H, 'boards', n + '.dc.html'))
        pg.wait_for_load_state('networkidle'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(300)
        pg.locator('.s').screenshot(path=os.path.join(H, 'out', n + '.png'))
        if n == 'Today': shutil.copy(os.path.join(H, 'out', 'Today.png'), os.path.join(H, 'boards', 'render-Today.png'))
    b.close()
