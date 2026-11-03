# capture2.py <loc> <arm> <outdir>
# Real web render of the app per locale/arm. Writes:
#   phone-<screen>.png  (402x874 @3)   screens shown inside a phone mock
#   ipad-<screen>.png   (1032x1376 @2) screens for the iPad frames
#   crop-<name>.png     cards cut from a tall render (402x2600 @3.5)
import sys, asyncio, json, os
from playwright.async_api import async_playwright
from PIL import Image
loc, arm, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
os.makedirs(outdir, exist_ok=True)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot.py")).read()
CSSINIT = src[src.index('CJK ='):src.index('async def main')]
url = "loc=" + loc
exec(CSSINIT)
US = loc == "en-US"
CARDS_JS = r"""() => {
  const out = [];
  for (const el of document.querySelectorAll('div')) {
    const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    if (r.width < 100 || r.height < 30 || r.width > 401) continue;
    const bg = cs.backgroundColor; const rad = parseFloat(cs.borderTopLeftRadius) || 0;
    if (bg === 'rgba(0, 0, 0, 0)' || rad < 8) continue;
    out.push({x: r.x, y: r.y + window.scrollY, w: r.width, h: r.height, r: rad, bg,
      text: (el.innerText || '').replace(/\s+/g, ' ').trim()});
  }
  return out;
}"""
TAB = {"a": {"history": "redesign.car.tab.history", "garage": "redesign.tab.garage"}, "b": {}}[arm]

async def render(b, path, vw, vh, dpr, click=None, scroll=0, wait=3500):
    pg = await b.new_page(viewport={"width": vw, "height": vh}, device_scale_factor=dpr)
    await pg.add_init_script(INIT)
    if vw > 700: await pg.add_init_script("globalThis.__INSET_TOP = 24; globalThis.__INSET_BOTTOM = 20;")
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    await pg.goto(f"http://localhost:8088{path}?loc={loc}&arm={arm}", wait_until="networkidle", timeout=180000)
    await pg.evaluate("document.fonts.ready")
    await pg.wait_for_timeout(wait)
    if click:
        label = await pg.evaluate(f"globalThis.__t({json.dumps(click)})")
        await pg.get_by_text(label, exact=True).last.click()
        await pg.wait_for_timeout(4000)
    if scroll:
        await pg.evaluate(f"""() => {{ for (const el of document.querySelectorAll('div')) {{ const cs = getComputedStyle(el); if ((cs.overflowY === 'auto' || cs.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50) {{ el.scrollTop = {scroll}; }} }} }}""")
        await pg.wait_for_timeout(1200)
    await pg.evaluate("Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })))")
    await pg.wait_for_timeout(800)
    if errs: print(loc, arm, path, "ERR", errs[:2], file=sys.stderr)
    return pg

async def shot(b, name, path, vw, vh, dpr, **kw):
    pg = await render(b, path, vw, vh, dpr, **kw)
    await pg.screenshot(path=f"{outdir}/{name}.png")
    await pg.close()

def cards_main(cards):  # page-level cards: left edge 24, full column width
    return sorted([c for c in cards if 18 <= c["x"] <= 30 and c["w"] >= 340 and c["r"] < 100], key=lambda c: c["y"])

def history_rows(cards):
    import re
    return sorted([c for c in cards if c["h"] < 80 and c["w"] >= 300 and "·" in c["text"] and re.search(r"20(2[3-6])", c["text"])], key=lambda c: c["y"])

async def tall(b, path, picks, click=None):
    """picks: list of (name, selector(cards)->card or None, pad)"""
    S = 3.5
    pg = await render(b, path, 402, 2600, S, click=click)
    cards = await pg.evaluate(CARDS_JS)
    full = f"{outdir}/_tall-{path.strip('/').replace('/', '_') or 'home'}{'-'+click.split('.')[-1] if click else ''}.png"
    await pg.screenshot(path=full)
    await pg.close()
    im = Image.open(full).convert("RGB")
    meta = {}
    for name, sel, pad in picks:
        c = sel(cards)
        if not c: print(loc, arm, "MISSING", name, file=sys.stderr); continue
        box = (round((c["x"] - pad) * S), round((c["y"] - pad) * S), round((c["x"] + c["w"] + pad) * S), round((c["y"] + c["h"] + pad) * S))
        im.crop(box).save(f"{outdir}/crop-{name}.png")
        meta[name] = {"w": box[2] - box[0], "h": box[3] - box[1], "r": c["r"] * S, "text": c["text"][:120]}
    return meta

def idx(i):
    return lambda cs: (cards_main(cs)[i] if len(cards_main(cs)) > i else None)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        meta = {}
        want = lambda k: (only is None or k in only)
        if want("phone"):
            await shot(b, "phone-vehicle", "/vehicle/mazda", 402, 874, 3)
            await shot(b, "phone-settings", "/settings", 402, 874, 3)
            await shot(b, "phone-costs", "/insights", 402, 874, 3)
        if want("ipad"):
            for nm, pth in [("vehicle", "/vehicle/mazda"), ("settings", "/settings"), ("costs", "/insights"), ("home", "/")]:
                await shot(b, "ipad-" + nm, pth, 834, 1194, 2)
        if want("crops"):
            if arm == "a":
                meta.update(await tall(b, "/", [("hero", idx(0), 0), ("nextup", idx(1), 0),
                    ("bubble", lambda cs: next((c for c in cs if c["r"] >= 14 and c["w"] < 330 and c["y"] < 400 and c["x"] > 60), None), 0)]))
                meta.update(await tall(b, "/", [("car0", idx(0), 0), ("car1", idx(1), 0), ("car2", idx(2), 0)], click=TAB["garage"]))
                meta.update(await tall(b, "/vehicle/mazda", [("overdue", idx(0), 0), ("todo", idx(1), 0)] + ([("recalls", idx(3), 0)] if US else [])))
                meta.update(await tall(b, "/vehicle/mazda", [("record", lambda cs: (history_rows(cs)[6] if len(history_rows(cs)) > 6 else None), 0)], click=TAB["history"]))
            else:
                meta.update(await tall(b, "/", [("car0", idx(0), 0), ("car1", idx(1), 0), ("car2", idx(2), 0)]))
                vpicks = [("due0", idx(1), 0), ("due1", idx(2), 0),
                          ("record", lambda cs: (history_rows(cs)[6] if len(history_rows(cs)) > 6 else None), 0)]
                if US: vpicks.append(("recalls", idx(3), 0))
                meta.update(await tall(b, "/vehicle/mazda", vpicks))
            meta.update(await tall(b, "/insights", [("total", idx(0), 0), ("byvehicle", idx(2), 0)]))
            meta.update(await tall(b, "/settings", [("privacy", idx(0), 0), ("records", idx(1), 0)]))
            json.dump(meta, open(f"{outdir}/crops.json", "w"), ensure_ascii=False, indent=1)
        await b.close()
asyncio.run(main())
