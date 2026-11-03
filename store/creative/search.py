#!/usr/bin/env python3
"""Compose the iOS 27 search results asset (3:2, 3840x2560) in the v3 dark look.

usage: search.py <locale> [outdir] [--guides]
Everything that must read sits inside the search safe area (2168x1030 at 836,765,
from Apple's template PSD). Headline left, the garage card right: the overdue oil
change from the header, a service due soon and one on track, so the three states
the app tracks are visible at search size. Service and badge words come from the
app's own catalog; strings in search_strings.json.
"""
import asyncio, json, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from header import ROOT, STR, RED, fonts_css, u  # noqa: E402

ROWS = json.load(open(ROOT / 'search_strings.json'))
W, H = 3840, 2560
SAFE = (836, 765, 2168, 1030)
AMBER, GREEN = '#f5a524', '#34c759'


def row(title, sub, pill, color, last=False):
    sep = '' if last else 'border-bottom:2px solid rgba(255,255,255,.08);'
    return f'''<div class="row" style="{sep}">
  <div class="bar" style="background:{color};box-shadow:0 0 22px {color}aa"></div>
  <div class="txt"><div class="t">{title}</div><div class="st">{sub}</div></div>
  <div class="pill" style="background:{color};{'color:#1a1206;' if color == AMBER else ''}">{pill}</div>
</div>'''


def body(s, r):
    sx, sy, sw, sh = SAFE
    cy = sy + sh / 2
    return f'''
<div class="glow" style="left:{sx + sw - 1900}px;top:{cy - 900}px;width:2400px;height:1800px;background:radial-gradient(closest-side,rgba(150,28,18,.55),rgba(150,28,18,0))"></div>
<div class="glow" style="left:{sx + sw - 1250}px;top:{cy - 420}px;width:1200px;height:840px;background:radial-gradient(closest-side,rgba(240,64,47,.26),rgba(240,64,47,0))"></div>
<div class="beam" style="top:{sy + sh - 120}px;left:0;width:{sx + 60}px;transform:rotate(-1.2deg)"></div>
<div class="beam" style="top:{sy + sh - 160}px;left:{sx + sw - 40}px;width:{W - sx - sw + 40}px;transform:rotate(1.4deg)"></div>
<div id="safe" style="position:absolute;left:{sx}px;top:{sy}px;width:{sw}px;height:{sh}px;display:flex;align-items:center;gap:80px">
  <div class="hl"><div>{s["line1"]}</div><div style="color:{RED}">{s["line2"]}</div></div>
  <div class="card">
    <div class="car">{r["car"]}</div>
    {row(s["cardTitle"], r["overdueSub"], s["pill"], RED)}
    {row(r["soonTitle"], r["soonSub"], r["soonPill"], AMBER)}
    {row(r["okTitle"], r["okSub"], r["okPill"], GREEN, last=True)}
  </div>
</div>'''


def page(s, r, lang, guides):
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
/* each line stays whole */ .hl>div{{white-space:nowrap}}
.hl{{flex:0 0 940px;min-width:0;max-width:940px;font-weight:700;font-size:172px;line-height:1.02;letter-spacing:-4px;color:#fff}}
.card{{flex:1;min-width:0;box-sizing:border-box;padding:48px 60px 20px;border-radius:72px;
  background:linear-gradient(180deg,#2e3138,#202329);border:2px solid rgba(255,255,255,.16);
  box-shadow:0 0 160px rgba(240,64,47,.20),0 70px 140px rgba(0,0,0,.7),0 16px 32px rgba(0,0,0,.4),
    inset 0 2px 0 rgba(255,255,255,.10),inset 0 -3px 0 rgba(0,0,0,.35)}}
.car{{font-weight:600;font-size:40px;letter-spacing:1px;color:#8d939c;text-transform:uppercase;padding:0 0 10px}}
.row{{display:flex;align-items:center;gap:38px;padding:44px 0}}
.bar{{width:14px;align-self:stretch;border-radius:6px}}
.txt{{flex:1;min-width:0}}
.t{{font-weight:700;font-size:72px;color:#fff;letter-spacing:-.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.st{{font-weight:500;font-size:44px;color:#aab0b8;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.pill{{font-weight:600;font-size:36px;letter-spacing:2px;color:#fff;padding:18px 36px;border-radius:999px;white-space:nowrap;text-transform:uppercase}}
</style></head><body><div id="f">{body(s, r)}{g}</div></body></html>'''


async def render(jobs):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--allow-file-access-from-files'])
        for html_path, out in jobs:
            pg = await br.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
            await pg.goto(u(html_path))
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(150)
            # shrink the headline until no word overflows its column; shrink row titles until none is cut
            await pg.evaluate('''() => { const s = document.getElementById('safe'), hl = s.querySelector('.hl');
              for (let px = 172; px > 80 && ([...hl.children].some(d => d.scrollWidth > hl.clientWidth) || hl.scrollHeight > s.clientHeight - 40); px -= 4)
                hl.style.fontSize = px + 'px';
              for (const sel of ['.t', '.st']) {
                const els = [...s.querySelectorAll(sel)];
                let px = parseFloat(getComputedStyle(els[0]).fontSize);
                while (px > 28 && els.some(e => e.scrollWidth > e.clientWidth)) { px -= 2; els.forEach(e => e.style.fontSize = px + 'px'); }
              } }''')
            over = await pg.evaluate('''() => { const s = document.getElementById('safe'), b = s.getBoundingClientRect();
              const cut = [...s.querySelectorAll('.t,.st')].some(e => e.scrollWidth > e.clientWidth);
              return cut || [...s.querySelectorAll('.hl,.card')].some(e => { const r = e.getBoundingClientRect();
                return r.left < b.left || r.right > b.right || r.top < b.top || r.bottom > b.bottom; }); }''')
            if over:
                print('WARN content spills out of the safe area or is cut:', out)
            await pg.screenshot(path=str(out), clip={'x': 0, 'y': 0, 'width': W, 'height': H})
            await pg.close()
            Image.open(out).convert('RGB').save(out)  # spec: no alpha
            print('ok', out)
        await br.close()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    guides = '--guides' in sys.argv
    loc = args[0]
    outdir = Path(args[1] if len(args) > 1 else ROOT / 'out' / loc)
    outdir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, g in [('search', False)] + ([('search-guides', True)] if guides else []):
        hp = outdir / f'{name}.html'
        hp.write_text(page(STR[loc], ROWS[loc], loc.split('-')[0], g))
        jobs.append((hp, outdir / f'{name}.png'))
    asyncio.run(render(jobs))


if __name__ == '__main__':
    main()
