#!/usr/bin/env python3
"""Animated product page header: the v3 dark header from header.py, in motion.

usage: header_anim.py <locale> [outdir]
Writes <outdir>/header.mp4: 3840x1646, 30 fps, a 10 s seamless loop (the API's header
video spec: 10-30 s, 30/60 fps, no audio required; it loops and starts muted). Motion stays small and slow:
the card floats, a gleam crosses it once per loop and then the red headline line,
the pill and glows breathe. Every motion's period divides the loop, so frame 240
is frame 0 and the loop has no seam. No audio track: a silent one would only add an
unmute button that plays nothing.
"""
import asyncio, math, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from header import ROOT, STR, W, H, page, u  # noqa: E402

FPS, SECONDS = 30, 10
FRAMES = FPS * SECONDS

# Extra layers on top of the still page: a gleam band inside the card, a shine over line 2.
EXTRA_CSS = '''
.card{overflow:hidden;will-change:transform}
.gleam{position:absolute;top:-40%;left:0;width:420px;height:180%;pointer-events:none;
  background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.07) 30%,rgba(255,255,255,.20) 50%,rgba(255,255,255,.07) 70%,rgba(255,255,255,0));
  transform:translateX(-600px) rotate(18deg);mix-blend-mode:screen}
.shine{position:relative;display:inline-block}
.shine::after{content:attr(data-t);position:absolute;inset:0;color:transparent;
  background:linear-gradient(100deg,rgba(255,255,255,0) calc(var(--sx) - 12%),rgba(255,220,210,.85) var(--sx),rgba(255,255,255,0) calc(var(--sx) + 12%));
  -webkit-background-clip:text;background-clip:text}
'''

SETUP_JS = '''() => {
  const card = document.querySelector('.card');
  const g = document.createElement('div'); g.className = 'gleam'; card.appendChild(g);
  const l2 = document.querySelector('.hl > div:nth-child(2)');
  const span = document.createElement('span'); span.className = 'shine';
  span.textContent = l2.textContent; span.dataset.t = l2.textContent; span.style.setProperty('--sx', '-50%');
  l2.textContent = ''; l2.appendChild(span);
  window.__base = {
    glows: [...document.querySelectorAll('.glow')],
    beams: [...document.querySelectorAll('.beam')].map(b => [b, b.style.transform]),
  };
}'''

# t in seconds within [0, SECONDS). All periods divide 10 s.
FRAME_JS = '''(t) => {
  const TAU = Math.PI * 2;
  const s = (p, ph = 0) => Math.sin(TAU * t / p + ph);
  const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
  const card = document.querySelector('.card');
  const lift = s(5) * 14;                       // float: 5 s period, +-14 px
  const tilt = s(10, 1.2) * 0.35;                // a breath of tilt
  card.style.transform = `translateY(${-lift}px) rotate(${tilt}deg)`;
  const near = 0.5 + 0.5 * s(5);                // higher = shadow softer and wider
  card.style.boxShadow = `0 0 ${140 + 30 * near}px rgba(240,64,47,${0.20 + 0.08 * near}),` +
    `0 ${64 + 18 * near}px ${128 + 30 * near}px rgba(0,0,0,${0.72 - 0.08 * near}),0 16px 32px rgba(0,0,0,.4),` +
    'inset 0 2px 0 rgba(255,255,255,.10),inset 0 -3px 0 rgba(0,0,0,.35)';
  // gleam across the card: 2.6 s -> 3.8 s
  const gp = ease((t - 2.6) / 1.2);
  const w = card.clientWidth;
  document.querySelector('.gleam').style.transform = `translateX(${-600 + gp * (w + 1200)}px) rotate(18deg)`;
  // shine across the red line: 7.0 s -> 8.1 s
  const sp = ease((t - 7.0) / 1.1);
  document.querySelector('.shine').style.setProperty('--sx', `${-30 + sp * 160}%`);
  // pill and bar breathe: 2 s period
  const pb = 0.5 + 0.5 * s(2);
  document.querySelector('.pill').style.boxShadow = `0 10px ${28 + 22 * pb}px rgba(240,64,47,${0.40 + 0.30 * pb})`;
  document.querySelector('.bar').style.boxShadow = `0 0 ${20 + 18 * pb}px rgba(240,64,47,${0.7 + 0.3 * pb})`;
  // glows breathe slowly, beams shimmer
  const [g1, g2] = window.__base.glows;
  g1.style.opacity = 0.85 + 0.15 * s(10);
  g2.style.opacity = 0.75 + 0.25 * s(5, 0.8);
  window.__base.beams.forEach(([b, tr], i) => { b.style.opacity = 0.75 + 0.25 * s(2, i * 1.7); });
}'''


async def frames(html_path, frame_dir):
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(args=['--allow-file-access-from-files'])
        pg = await br.new_page(viewport={'width': W, 'height': H}, device_scale_factor=1)
        await pg.goto(u(html_path))
        await pg.evaluate('document.fonts.ready')
        await pg.wait_for_timeout(150)
        # same headline fit as the still
        await pg.evaluate('''() => { const s = document.getElementById('safe'), hl = s.querySelector('.hl');
          hl.style.whiteSpace = 'nowrap';
          for (let px = 150; px > 90 && (hl.scrollWidth > s.clientWidth - 40 || s.scrollHeight > s.clientHeight); px -= 4)
            hl.style.fontSize = px + 'px'; }''')
        await pg.evaluate(SETUP_JS)
        for i in range(FRAMES):
            await pg.evaluate(FRAME_JS, i / FPS)
            await pg.screenshot(path=str(frame_dir / f'{i:04d}.png'), clip={'x': 0, 'y': 0, 'width': W, 'height': H})
        await br.close()


def encode(frame_dir, out):
    # H.264 High, yuv420p, no audio.
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(frame_dir / '%04d.png'),
                    '-c:v', 'libx264', '-profile:v', 'high', '-level', '5.1', '-pix_fmt', 'yuv420p',
                    '-crf', '16', '-preset', 'slow', '-r', str(FPS), '-an',
                    '-movflags', '+faststart', str(out)], check=True)


def main():
    loc = sys.argv[1]
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / 'out' / loc)
    outdir.mkdir(parents=True, exist_ok=True)
    html = page(STR[loc], loc.split('-')[0], False).replace('</style>', EXTRA_CSS + '</style>')
    hp = outdir / 'header-anim.html'
    hp.write_text(html)
    tmp = Path(tempfile.mkdtemp(prefix='hdr-'))
    try:
        asyncio.run(frames(hp, tmp))
        encode(tmp, outdir / 'header.mp4')
        shutil.copy(tmp / '0000.png', outdir / 'header-anim-0000.png')
        shutil.copy(tmp / f'{int(3.2 * FPS):04d}.png', outdir / 'header-anim-gleam.png')
        shutil.copy(tmp / f'{int(7.55 * FPS):04d}.png', outdir / 'header-anim-shine.png')
    finally:
        shutil.rmtree(tmp)
    print('ok', outdir / 'header.mp4')


if __name__ == '__main__':
    main()
