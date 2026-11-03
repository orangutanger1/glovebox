import sys, asyncio, json
from playwright.async_api import async_playwright
# usage: shot.py url out.png [wait_ms] [js_to_eval_before_shot]
url, out = sys.argv[1], sys.argv[2]
wait = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
js = sys.argv[4] if len(sys.argv) > 4 else None
CJK = "NotoSansKR" if "loc=ko" in url else "NotoSansJP"
CSS = f"""
@font-face{{font-family:"BlinkMacSystemFont";src:url(/fonts/SF-Pro.ttf) format("truetype");font-weight:1 1000;font-stretch:30% 150%;}}
@font-face{{font-family:"Segoe UI";src:url(/fonts/{CJK}.ttf) format("truetype");font-weight:1 1000;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Light.otf);font-weight:300;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Regular.otf);font-weight:400;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Medium.otf);font-weight:500;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Semibold.otf);font-weight:600;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Bold.otf);font-weight:700;}}
@font-face{{font-family:"SFT";src:url(/fonts/SF-Pro-Text-Heavy.otf);font-weight:800;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Light.otf);font-weight:300;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Regular.otf);font-weight:400;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Medium.otf);font-weight:500;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Semibold.otf);font-weight:600;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Bold.otf);font-weight:700;}}
@font-face{{font-family:"SFD";src:url(/fonts/SF-Pro-Display-Heavy.otf);font-weight:800;}}
* {{ -webkit-font-smoothing: antialiased; }}
::-webkit-scrollbar{{display:none}}
"""
INIT = "document.addEventListener('DOMContentLoaded',()=>{"+' const TR={6:.24,7:.23,8:.21,9:.17,10:.12,11:.06,12:0,13:-.08,14:-.15,15:-.23,16:-.31,17:-.43,18:-.44,19:-.45,20:-.45,21:-.36,22:-.26,23:-.17,24:-.07,25:.01,26:.08,27:.15,28:.38,29:.38,30:.37,31:.36,32:.35,33:.35,34:.37,35:.37,36:.37,37:.37,38:.37,39:.38,40:.37}; function trk(px){const k=Math.round(px); if(TR[k]!==undefined) return TR[k]; return k>40?Math.max(0.0, .37-(k-40)*0.004):.24;} function fix(){for(const el of document.querySelectorAll(\'div,span\')){ if(el.dataset.sf) continue; const cs=getComputedStyle(el); if(!cs.fontFamily.startsWith(\'-apple-system\')) continue; const px=parseFloat(cs.fontSize); el.style.fontFamily=(px>=20?\'SFD\':\'SFT\')+\', "Segoe UI", sans-serif\'; if(cs.letterSpacing===\'normal\') el.style.letterSpacing=trk(px)+\'px\'; el.dataset.sf=\'1\';}} setInterval(fix,150); '+"const s=document.createElement('style');s.textContent=%s;document.head.appendChild(s);});" % json.dumps(CSS)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(reduced_motion="reduce", viewport={"width": 402, "height": 874}, device_scale_factor=3)
        await pg.add_init_script(INIT)
        logs = []
        pg.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"[:600]))
        pg.on("console", lambda m: m.type == "error" and logs.append(f"ERR: {m.text}"[:400]))
        await pg.goto(url, wait_until="networkidle", timeout=180000)
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(wait)
        if js:
            r = await pg.evaluate(js)
            if r is not None: print("JS:", r)
            await pg.wait_for_timeout(wait)
        await pg.screenshot(path=out)
        for l in logs[-15:]: print(l)
        await b.close()
asyncio.run(main())
