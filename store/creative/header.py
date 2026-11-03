#!/usr/bin/env python3
"""Compose the iOS 27 product page header (3840x1646) in the v3 dark look.

usage: header.py <locale> [outdir] [--guides]
Everything that must read sits inside Apple's art safe area (1646x661 at 1097,493,
from the official template PSD); outside it is mood only, since devices crop it.
--guides also writes header-guides.png with the safe area outlined.
"""
import asyncio, json, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
SF = ROOT.parent / 'v5' / 'fonts'  # SF Pro Display from Apple's SF-Pro.dmg (not committed)
STR = json.load(open(ROOT / 'strings.json'))
W, H = 3840, 1646
SAFE = (1097, 493, 1646, 661)  # x, y, w, h
RED = '#f0402f'


def u(p):
    return Path(p).resolve().as_uri()


def fonts_css():
    f = [f"@font-face{{font-family:SFD;font-weight:{w};src:url({u(SF / f'SF-Pro-Display-{n}.otf')})}}"
         for w, n in [(700, 'Bold'), (600, 'Semibold'), (500, 'Medium')]]
    f.append(f"@font-face{{font-family:NJP;src:url({u(ROOT.parent / 'fonts/NotoSansJP.ttf')})}}")
    f.append(f"@font-face{{font-family:NKR;src:url({u(ROOT.parent / 'fonts/NotoSansKR.ttf')})}}")
    return '\n'.join(f)


def body(s):
    sx, sy, sw, sh = SAFE
    cx = sx + sw / 2
    return f'''
<div class="glow" style="left:{cx - 1500}px;top:{sy + 120}px;width:3000px;height:1300px;background:radial-gradient(closest-side,rgba(150,28,18,.55),rgba(150,28,18,0))"></div>
<div class="glow" style="left:{cx - 700}px;top:{sy + 300}px;width:1400px;height:700px;background:radial-gradient(closest-side,rgba(240,64,47,.28),rgba(240,64,47,0))"></div>
<div class="beam" style="top:{sy + sh - 150}px;left:0;width:{sx + 40}px;transform:rotate(-1.2deg)"></div>
<div class="beam" style="top:{sy + sh - 190}px;left:{sx + sw - 40}px;width:{W - sx - sw + 40}px;transform:rotate(1.4deg)"></div>
<div id="safe" style="position:absolute;left:{sx}px;top:{sy}px;width:{sw}px;height:{sh}px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:52px">
  <div class="hl"><div>{s["line1"]}</div><div style="color:{RED}">{s["line2"]}</div></div>
  <div class="card">
    <div class="bar"></div>
    <div class="txt"><div class="t">{s["cardTitle"]}</div><div class="st">{s["cardSub"]}</div></div>
    <div class="pill">{s["pill"]}</div>
  </div>
</div>'''


def page(s, lang, guides):
    sx, sy, sw, sh = SAFE
    g = (f'<div style="position:absolute;left:{sx}px;top:{sy}px;width:{sw}px;height:{sh}px;'
         'outline:6px dashed #3dff5a;z-index:9"></div>') if guides else ''
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{fonts_css()}
html,body{{margin:0}}
#f{{position:relative;width:{W}px;height:{H}px;overflow:hidden;
  background:linear-gradient(180deg,#17181d 0%,#0a0b0d 100%);font-family:SFD,-apple-system,sans-serif}}
:lang(ja) #f{{font-family:SFD,NJP,sans-serif}} :lang(ko) #f{{font-family:SFD,NKR,sans-serif}}
:lang(ja) .hl,:lang(ko) .hl{{letter-spacing:0}}
.glow{{position:absolute;border-radius:50%;filter:blur(40px)}}
.beam{{position:absolute;height:6px;background:linear-gradient(90deg,rgba(240,64,47,0),rgba(240,64,47,.9) 60%,rgba(240,64,47,.4));
  box-shadow:0 0 30px 6px rgba(240,64,47,.45);transform-origin:left center}}
.hl{{font-weight:700;font-size:150px;line-height:1.0;letter-spacing:-4px;color:#fff;text-align:center}}
.card{{position:relative;display:flex;align-items:center;gap:40px;width:1420px;box-sizing:border-box;padding:44px 48px 44px 40px;
  border-radius:56px;background:linear-gradient(180deg,#2e3138,#202329);border:2px solid rgba(255,255,255,.16);
  box-shadow:0 0 140px rgba(240,64,47,.22),0 64px 128px rgba(0,0,0,.7),0 16px 32px rgba(0,0,0,.4),
    inset 0 2px 0 rgba(255,255,255,.10),inset 0 -3px 0 rgba(0,0,0,.35)}}
.bar{{width:12px;align-self:stretch;border-radius:6px;background:{RED};box-shadow:0 0 24px rgba(240,64,47,.8)}}
.txt{{flex:1;min-width:0}}
.t{{font-weight:700;font-size:66px;color:#fff;letter-spacing:-.5px}}
.st{{font-weight:500;font-size:38px;color:#aab0b8;margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.pill{{font-weight:600;font-size:34px;letter-spacing:2px;color:#fff;background:{RED};padding:18px 36px;border-radius:999px;
  box-shadow:0 10px 28px rgba(240,64,47,.45)}}
</style></head><body><div id="f">{body(s)}{g}</div></body></html>'''


async def render(jobs):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--allow-file-access-from-files'])
        for html_path, out in jobs:
            pg = await br.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
            await pg.goto(u(html_path))
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(150)
            # long translations: shrink the headline until each line fits the safe width on one line
            await pg.evaluate('''() => { const s = document.getElementById('safe'), hl = s.querySelector('.hl');
              hl.style.whiteSpace = 'nowrap';
              for (let px = 150; px > 90 && (hl.scrollWidth > s.clientWidth - 40 || s.scrollHeight > s.clientHeight); px -= 4)
                hl.style.fontSize = px + 'px'; }''')
            over = await pg.evaluate('''() => { const s = document.getElementById('safe');
              return [...s.querySelectorAll('.hl,.card')].some(e => { const r = e.getBoundingClientRect(), b = s.getBoundingClientRect();
                return r.left < b.left || r.right > b.right || r.top < b.top || r.bottom > b.bottom; }) || s.scrollHeight > s.clientHeight; }''')
            if over:
                print('WARN content spills out of the safe area:', out)
            await pg.screenshot(path=str(out), clip={'x': 0, 'y': 0, 'width': W, 'height': H})
            await pg.close()
            Image.open(out).convert('RGB').save(out)  # header spec: PNG, no alpha
            print('ok', out)
        await br.close()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    guides = '--guides' in sys.argv
    loc = args[0]
    outdir = Path(args[1] if len(args) > 1 else ROOT / 'out' / loc)
    outdir.mkdir(parents=True, exist_ok=True)
    s, lang = STR[loc], loc.split('-')[0]
    jobs = []
    for name, g in [('header', False)] + ([('header-guides', True)] if guides else []):
        hp = outdir / f'{name}.html'
        hp.write_text(page(s, lang, g))
        jobs.append((hp, outdir / f'{name}.png'))
    asyncio.run(render(jobs))


if __name__ == '__main__':
    main()
