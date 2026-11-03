"""Classic+ v2 ("Paper") boards. One token set, one component vocabulary.
Writes boards/<Name>.dc.html (local asset paths: assets/...). render.py screenshots them."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'boards'); os.makedirs(OUT, exist_ok=True)

FONTS = '<link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&amp;family=Inter:opsz,wght@14..32,400..800&amp;display=swap" rel="stylesheet">'

CSS = r"""
body{margin:0;background:#E9E6DF}
.s{width:390px;height:844px;position:relative;overflow:hidden;background:#F3F1EC;color:#121212;font-family:Inter,-apple-system,system-ui,sans-serif;-webkit-font-smoothing:antialiased;font-optical-sizing:auto}
.s *{box-sizing:border-box}
.s.dark{background:#0B0B0C;color:#F2F1EE}
.sb{position:absolute;left:0;right:0;top:0;height:54px;display:flex;align-items:center;justify-content:space-between;padding:6px 30px 0 40px;font-size:17px;font-weight:600;letter-spacing:-.2px;z-index:5}
.sb svg{display:block}
.eb{font-family:'DM Mono',ui-monospace,monospace;font-size:11px;line-height:14px;font-weight:500;letter-spacing:.12em;text-transform:uppercase;color:rgba(18,18,18,.46)}
.dark .eb{color:rgba(242,241,238,.5)}
.lt{font-size:34px;line-height:40px;font-weight:720;letter-spacing:-1px;margin:0}
.h2{font-size:24px;line-height:29px;font-weight:700;letter-spacing:-.5px;margin:0}
.h3{font-size:20px;line-height:25px;font-weight:700;letter-spacing:-.35px;margin:0}
.b1{font-size:17px;line-height:23px;letter-spacing:-.2px}
.b2{font-size:15px;line-height:20px;letter-spacing:-.1px}
.cap{font-size:13px;line-height:17px}
.m{color:rgba(18,18,18,.52)} .dark .m{color:rgba(242,241,238,.56)}
.f{color:rgba(18,18,18,.34)}
.num{font-variant-numeric:tabular-nums}
.mono{font-family:'DM Mono',ui-monospace,monospace;letter-spacing:.02em}
.red{color:#D23A2E} .green{color:#2E9A58}
.card{background:#FFFFFF;border-radius:24px;box-shadow:0 1px 2px rgba(18,18,18,.04),0 8px 24px -12px rgba(18,18,18,.08)}
.dark .card{background:#17181A;box-shadow:none}
.rows .row{display:flex;align-items:center;gap:14px;min-height:70px;padding:0 18px 0 14px;position:relative}
.rows .row+.row:before{content:"";position:absolute;top:0;left:72px;right:0;height:1px;background:rgba(18,18,18,.07)}
.obj{object-fit:contain;display:block;flex:none}
.well{width:48px;height:48px;border-radius:14px;background:#F3F1EC;display:flex;align-items:center;justify-content:center;flex:none}
.well img{width:38px;height:38px}
.grow{flex:1;min-width:0}
.pill{height:56px;border-radius:999px;background:#121212;color:#FFFFFF;font-size:17px;font-weight:600;letter-spacing:-.2px;display:flex;align-items:center;justify-content:center;text-decoration:none;border:0;width:100%}
.dark .obj{filter:invert(.9)}
.dark .well{background:#232427}
.dark .round{background:#1C1D20;color:#F2F1EE;box-shadow:none}
.dark .bar{background:#2A2B2E} .dark .bar i{background:#F2F1EE}
.dark .rows .row+.row:before{background:rgba(255,255,255,.07)}
.dark .tabbar{background:rgba(28,29,32,.92);box-shadow:0 0 0 1px rgba(255,255,255,.06)}
.dark .tab{color:rgba(242,241,238,.4)} .dark .tab.on{color:#F2F1EE}
.dark .plus{background:#F2F1EE;color:#0B0B0C}
.dark .fade{background:linear-gradient(rgba(11,11,12,0),#0B0B0C 62%)}
.floor{display:none}
.dark .floor{display:block;position:absolute;left:10px;right:10px;top:290px;height:80px;background:radial-gradient(50% 50% at 50% 50%,rgba(255,255,255,.09),rgba(255,255,255,0));border-radius:50%}
.dark .pill{background:#F2F1EE;color:#0B0B0C}
.ghost{height:44px;font-size:15px;font-weight:600;color:rgba(18,18,18,.52);display:flex;align-items:center;justify-content:center;text-decoration:none}
.round{width:40px;height:40px;border-radius:999px;background:#FFFFFF;display:flex;align-items:center;justify-content:center;box-shadow:0 1px 2px rgba(18,18,18,.06);color:#121212;flex:none}
.bar{height:6px;border-radius:3px;background:#ECE9E2;overflow:hidden}
.bar i{display:block;height:6px;border-radius:3px;background:#121212}
.chip{display:inline-flex;align-items:center;height:24px;padding:0 9px;border-radius:999px;font-size:12px;font-weight:600;letter-spacing:0}
.chip.ink{background:#121212;color:#fff} .chip.redc{background:#FBE6E3;color:#C2352A} .chip.soft{background:#ECE9E2;color:rgba(18,18,18,.62)}
.tabs{position:absolute;left:20px;right:20px;bottom:28px;display:flex;gap:10px;z-index:6}
.tabbar{flex:1;height:64px;border-radius:999px;background:rgba(255,255,255,.94);backdrop-filter:blur(20px);box-shadow:0 10px 30px -10px rgba(18,18,18,.22),0 0 0 1px rgba(18,18,18,.04);display:flex;align-items:center;justify-content:space-around;padding:0 8px}
.tab{display:flex;flex-direction:column;align-items:center;gap:3px;font-size:10.5px;font-weight:600;color:rgba(18,18,18,.4);width:72px}
.tab.on{color:#121212}
.plus{width:64px;height:64px;border-radius:999px;background:#121212;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:0 10px 30px -10px rgba(18,18,18,.5)}
.fade{position:absolute;left:0;right:0;bottom:0;height:150px;background:linear-gradient(rgba(243,241,236,0),#F3F1EC 62%);z-index:4}
.seg{display:flex;height:40px;border-radius:999px;background:#E8E5DE;padding:3px}
.seg span{flex:1;display:flex;align-items:center;justify-content:center;border-radius:999px;font-size:14px;font-weight:600;color:rgba(18,18,18,.5)}
.seg span.on{background:#fff;color:#121212;box-shadow:0 1px 3px rgba(18,18,18,.1)}
.check{width:28px;height:28px;border-radius:999px;border:1.5px solid rgba(18,18,18,.2);flex:none}
.check.done{background:#121212;border-color:#121212;display:flex;align-items:center;justify-content:center}
.prog{height:4px;border-radius:2px;background:rgba(18,18,18,.08)}
.prog i{display:block;height:4px;border-radius:2px;background:#121212}
.opt{display:flex;align-items:center;justify-content:space-between;height:62px;padding:0 18px;border-radius:18px;background:#fff;font-size:17px;font-weight:550;letter-spacing:-.2px}
.opt.on{box-shadow:inset 0 0 0 2px #121212}
.radio{width:22px;height:22px;border-radius:999px;border:1.5px solid rgba(18,18,18,.22)}
.opt.on .radio{border:7px solid #121212}
"""

SB = '''<div class="sb"><span>9:41</span><span style="display:flex;gap:6px;align-items:center">
<svg width="18" height="12" viewBox="0 0 18 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>
<svg width="16" height="12" viewBox="0 0 16 12" fill="currentColor"><path d="M8 2.6c2.2 0 4.2.9 5.7 2.3l1.1-1.1A9.6 9.6 0 0 0 8 1 9.6 9.6 0 0 0 1.2 3.8l1.1 1.1A8 8 0 0 1 8 2.6zm0 3.2c1.3 0 2.5.5 3.4 1.3l1.1-1.1A6.4 6.4 0 0 0 8 4.2c-1.7 0-3.3.7-4.5 1.8l1.1 1.1c.9-.8 2.1-1.3 3.4-1.3zM8 9c-.6 0-1.1.2-1.5.6L8 11.1l1.5-1.5C9.1 9.2 8.6 9 8 9z"/></svg>
<svg width="27" height="13" viewBox="0 0 27 13" fill="none"><rect x=".5" y=".5" width="23" height="12" rx="3.5" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="20" height="9" rx="2" fill="currentColor"/><path d="M25 4.5v4c.8-.3 1.3-1.1 1.3-2s-.5-1.7-1.3-2z" fill="currentColor" opacity=".45"/></svg>
</span></div>'''

def ico(name, w=24, sw=1.8):
    p = {
        'today': '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/>',
        'road': '<path d="M8 3 5 21M16 3l3 18M12 4v2.5M12 10.5v3M12 17.5V20"/>',
        'car': '<path d="M4 15.5v-3l1.8-4.6A2 2 0 0 1 7.7 6.6h8.6a2 2 0 0 1 1.9 1.3l1.8 4.6v3"/><rect x="3" y="12.5" width="18" height="5" rx="1.6"/><path d="M6 17.5V19M18 17.5V19"/>',
        'plus': '<path d="M12 5v14M5 12h14"/>',
        'back': '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
        'more': '<circle cx="6" cy="12" r="1.3" fill="currentColor"/><circle cx="12" cy="12" r="1.3" fill="currentColor"/><circle cx="18" cy="12" r="1.3" fill="currentColor"/>',
        'chev': '<path d="m9.5 6 6 6-6 6"/>',
        'close': '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
        'tick': '<path d="m5.5 12.5 4 4 9-9"/>',
        'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M6 6l1.4 1.4M16.6 16.6 18 18M6 18l1.4-1.4M16.6 7.4 18 6"/>',
        'bell': '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5H5z"/><path d="M10 20.5h4"/>',
    }[name]
    return f'<svg width="{w}" height="{w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'

def tabs(on):
    t = [('today', 'Today'), ('road', 'Upcoming'), ('car', 'Garage')]
    items = ''.join(f'<div class="tab{" on" if k == on else ""}">{ico(k, 24, 2 if k == on else 1.8)}<span>{lab}</span></div>' for k, lab in t)
    return f'<nav class="tabs" aria-label="Tabs"><div class="tabbar">{items}</div><div class="plus" aria-label="Log">{ico("plus", 26, 2.2)}</div></nav>'

def O(name, size, extra=''):
    return f'<img class="obj" src="assets/o-{name}.png" alt="" style="width:{size}px;height:{size}px;{extra}">'

def page(title, body, dark=False):
    dark = dark or title.endswith('dark')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>{CSS}</style>
</helmet>
<div class="s{' dark' if dark else ''}">
{SB}
{body}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":390,"height":844}}}}'>
class Component extends DCLogic {{ renderVals() {{ return {{}}; }} }}
</script>
</body>
</html>
'''

B = {}

# ---------------------------------------------------------------- Today
B['Today'] = ('Today', f'''
<div style="position:absolute;left:20px;right:20px;top:62px;display:flex;justify-content:space-between;align-items:flex-start">
  <div><div class="eb">Monday, 2 November</div><h1 class="lt" style="margin-top:6px">Good morning.</h1>
  <div class="b1 m" style="margin-top:4px">One service due this month.</div></div>
  <div class="round" style="margin-top:2px">{ico('bell', 20)}</div>
</div>
<div class="floor"></div>
<img src="assets/car-hero.png" alt="Your car" style="position:absolute;left:28px;top:166px;width:334px">
<div style="position:absolute;left:0;right:0;top:346px;text-align:center">
  <div class="b1" style="font-weight:650">Mazda CX-5</div>
  <div class="cap m num" style="margin-top:2px">48,210 mi</div>
</div>
<div class="card" style="position:absolute;left:16px;right:16px;top:404px;padding:20px 20px 18px">
  <div style="display:flex;gap:12px">
    <div class="grow">
      <div class="eb">Next up</div>
      <h2 class="h2" style="margin-top:8px">Oil change</h2>
      <div class="b2 m num" style="margin-top:3px">In 1,200 mi · around 4 Dec</div>
    </div>
    {O('oil', 92, 'margin:-6px -4px 0 0')}
  </div>
  <div class="bar" style="margin-top:16px"><i style="width:80%"></i></div>
  <div class="cap m num" style="margin-top:8px;display:flex;justify-content:space-between"><span>4,800 of 6,000 mi since the last</span><span>80%</span></div>
</div>
<div style="position:absolute;left:20px;right:20px;top:616px;display:flex;justify-content:space-between;align-items:baseline">
  <h3 class="h3">Coming up</h3><span class="b2 m">See all</span>
</div>
<div class="card rows" style="position:absolute;left:16px;right:16px;top:654px">
  <div class="row"><div class="well">{O('tire', 38)}</div><div class="grow"><div class="b1" style="font-weight:600">Tire rotation</div><div class="cap m num">In 2,400 mi</div></div><span class="cap m num">Jan</span></div>
  <div class="row"><div class="well">{O('filter', 38)}</div><div class="grow"><div class="b1" style="font-weight:600">Engine air filter</div><div class="cap m num">In 5,800 mi</div></div><span class="cap m num">Apr</span></div>
</div>
<div class="fade"></div>
{tabs('today')}
''')

B['TodayDark'] = ('Today · dark', B['Today'][1])

# ---------------------------------------------------------------- Today, overdue (state)
B['TodayOverdue'] = ('Today · overdue', f'''
<div style="position:absolute;left:20px;right:20px;top:62px;display:flex;justify-content:space-between;align-items:flex-start">
  <div><div class="eb">Monday, 2 November</div><h1 class="lt" style="margin-top:6px">Good morning.</h1>
  <div class="b1 m" style="margin-top:4px">One thing needs doing.</div></div>
  <div class="round" style="margin-top:2px">{ico('bell', 20)}</div>
</div>
<div class="floor"></div>
<img src="assets/car-hero.png" alt="Your car" style="position:absolute;left:28px;top:166px;width:334px">
<div style="position:absolute;left:0;right:0;top:346px;text-align:center">
  <div class="b1" style="font-weight:650">Mazda CX-5</div>
  <div class="cap m num" style="margin-top:2px">48,210 mi</div>
</div>
<div class="card" style="position:absolute;left:16px;right:16px;top:404px;padding:20px 20px 18px">
  <div style="display:flex;gap:12px">
    <div class="grow">
      <div class="eb" style="color:#D23A2E">Overdue</div>
      <h2 class="h2" style="margin-top:8px">Brake fluid</h2>
      <div class="b2 m num" style="margin-top:3px">Was due 12 Oct · 3 weeks ago</div>
    </div>
    {O('brakefluid', 92, 'margin:-6px -4px 0 0')}
  </div>
  <div style="display:flex;gap:10px;margin-top:16px">
    <a class="pill" style="height:46px;font-size:15px;flex:1">Log it</a>
    <a class="pill" style="height:46px;font-size:15px;flex:1;background:#F3F1EC;color:#121212">Snooze a week</a>
  </div>
</div>
<div style="position:absolute;left:20px;right:20px;top:616px;display:flex;justify-content:space-between;align-items:baseline">
  <h3 class="h3">Coming up</h3><span class="b2 m">See all</span>
</div>
<div class="card rows" style="position:absolute;left:16px;right:16px;top:654px">
  <div class="row"><div class="well">{O('oil', 38)}</div><div class="grow"><div class="b1" style="font-weight:600">Oil change</div><div class="cap m num">In 1,200 mi</div></div><span class="cap m num">Dec</span></div>
  <div class="row"><div class="well">{O('tire', 38)}</div><div class="grow"><div class="b1" style="font-weight:600">Tire rotation</div><div class="cap m num">In 2,400 mi</div></div><span class="cap m num">Jan</span></div>
</div>
<div class="fade"></div>
{tabs('today')}
''')

# ---------------------------------------------------------------- Upcoming (the road)
def stop(obj, name, when, right, state='', top=0):
    ring = {'here': '', 'past': 'opacity:.45;', 'over': ''}.get(state, '')
    col = ' red' if state == 'over' else ' m'
    return f'''<div style="display:flex;align-items:center;gap:16px;{ring}position:relative;height:84px">
  <div style="width:60px;height:60px;border-radius:999px;background:#fff;display:flex;align-items:center;justify-content:center;flex:none;box-shadow:0 1px 2px rgba(18,18,18,.05){';outline:2px solid #D23A2E;outline-offset:2px' if state=='over' else ''}">{O(obj, 44)}</div>
  <div class="grow"><div class="b1" style="font-weight:620">{name}</div><div class="cap num{col}" style="margin-top:2px">{when}</div></div>
  <span class="cap m num mono" style="font-size:12px">{right}</span></div>'''

B['Upcoming'] = ('Upcoming', f'''
<div style="position:absolute;left:20px;right:20px;top:62px">
  <div class="eb">Mazda CX-5</div><h1 class="lt" style="margin-top:6px">Upcoming</h1>
  <div class="b1 m" style="margin-top:4px">The road ahead, in the order it comes.</div>
</div>
<div style="position:absolute;left:20px;right:20px;top:184px">
  <div style="position:absolute;left:29px;top:30px;bottom:-400px;width:2px;background:repeating-linear-gradient(#121212 0 6px,transparent 6px 12px);opacity:.18"></div>
  {stop('sparkplug', 'Spark plugs', 'Done 9 Sep at 46,900 mi', 'DONE', 'past')}
  <div style="display:flex;align-items:center;gap:16px;height:64px;position:relative">
    <div style="width:60px;display:flex;justify-content:center;flex:none"><span style="width:16px;height:16px;border-radius:999px;background:#121212;box-shadow:0 0 0 6px rgba(18,18,18,.1)"></span></div>
    <div class="grow"><span class="chip ink num">You're here · 48,210 mi</span></div>
  </div>
  {stop('brakefluid', 'Brake fluid', 'Overdue · was due 12 Oct', 'NOW', 'over')}
  {stop('oil', 'Oil change', 'In 1,200 mi · around 4 Dec', '49,410')}
  {stop('tire', 'Tire rotation', 'In 2,400 mi · January', '50,610')}
  {stop('filter', 'Engine air filter', 'In 5,800 mi · April', '54,010')}
  {stop('inspection', 'Inspection', 'By 30 June', 'JUN')}
</div>
<div class="fade"></div>
{tabs('road')}
''')

# ---------------------------------------------------------------- Car (garage detail)
def todo(obj, name, when, done=False, over=False):
    c = ' red' if over else ' m'
    ck = f'<span class="check done">{ico("tick", 16, 2.4).replace("currentColor", "#fff")}</span>' if done else '<span class="check"></span>'
    return f'<div class="row"><div class="well">{O(obj, 38)}</div><div class="grow"><div class="b1" style="font-weight:600">{name}</div><div class="cap num{c}">{when}</div></div>{ck}</div>'

B['Car'] = ('Car · To-do', f'''
<div style="position:absolute;left:16px;right:16px;top:58px;display:flex;justify-content:space-between">
  <div class="round">{ico('back', 20)}</div><div class="round">{ico('more', 20)}</div>
</div>
<img src="assets/car-hero.png" alt="Your car" style="position:absolute;left:14px;top:96px;width:362px">
<div style="position:absolute;left:0;right:0;top:330px;text-align:center">
  <h1 class="lt" style="font-size:30px;line-height:36px">Mazda CX-5</h1>
  <div class="b2 m" style="margin-top:2px">2019 · Deep blue</div>
</div>
<div class="card" style="position:absolute;left:16px;right:16px;top:404px;display:grid;grid-template-columns:1fr 1fr 1fr;padding:16px 4px">
  <div style="text-align:center"><div class="h3 num">48,210</div><div class="cap m">miles</div></div>
  <div style="text-align:center;border-left:1px solid rgba(18,18,18,.07);border-right:1px solid rgba(18,18,18,.07)"><div class="h3 num">14</div><div class="cap m">services</div></div>
  <div style="text-align:center"><div class="h3 num">82%</div><div class="cap m">plan done</div></div>
</div>
<div style="position:absolute;left:16px;right:16px;top:496px"><div class="seg"><span class="on">To-do</span><span>Care plan</span><span>History</span></div></div>
<div class="card rows" style="position:absolute;left:16px;right:16px;top:552px">
  {todo('brakefluid', 'Brake fluid', 'Overdue · was due 12 Oct', over=True)}
  {todo('oil', 'Oil change', 'In 1,200 mi · around 4 Dec')}
  {todo('tire', 'Tire rotation', 'In 2,400 mi · January')}
  {todo('wiper', 'Wiper blades', 'Done today', done=True)}
</div>
<div class="fade" style="height:110px"></div>
{tabs('car')}
''')

# ---------------------------------------------------------------- Car · History (service matrix)
def matrix():
    months = 'NDJFMAMJJASO'
    rows = [('oil', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]), ('tire', [0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0]),
            ('brake', [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0]), ('filter', [0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]),
            ('battery', [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), ('wiper', [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1]),
            ('sparkplug', [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])]
    h = '<div style="display:grid;grid-template-columns:30px repeat(12,1fr);gap:5px;align-items:center">'
    h += '<span></span>' + ''.join(f'<span class="mono f" style="font-size:10px;text-align:center">{m}</span>' for m in months)
    for o, r in rows:
        h += f'<span>{O(o, 26)}</span>' + ''.join(
            f'<span style="height:20px;border-radius:6px;background:{"#121212" if v else "#EFECE5"}"></span>' for v in r)
    return h + '</div>'

def hist(obj, name, detail, cost):
    return f'<div class="row"><div class="well">{O(obj, 38)}</div><div class="grow"><div class="b1" style="font-weight:600">{name}</div><div class="cap m num">{detail}</div></div><span class="b2 num" style="font-weight:600">{cost}</span></div>'

B['History'] = ('Car · History', f'''
<div style="position:absolute;left:16px;right:16px;top:58px;display:flex;justify-content:space-between">
  <div class="round">{ico('back', 20)}</div><div class="round">{ico('more', 20)}</div>
</div>
<div style="position:absolute;left:20px;right:20px;top:112px">
  <div class="eb">Mazda CX-5</div><h1 class="lt" style="margin-top:6px">History</h1>
</div>
<div style="position:absolute;left:16px;right:16px;top:176px"><div class="seg"><span>To-do</span><span>Care plan</span><span class="on">History</span></div></div>
<div class="card" style="position:absolute;left:16px;right:16px;top:232px;padding:18px 16px 16px">
  <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px">
    <div><span class="h3 num">9 services</span><span class="b2 m"> this year</span></div><span class="b2 num" style="font-weight:600">$1,184</span>
  </div>
  {matrix()}
</div>
<div style="position:absolute;left:20px;top:534px" class="eb">October</div>
<div class="card rows" style="position:absolute;left:16px;right:16px;top:556px">
  {hist('oil', 'Oil change', '18 Oct · 47,410 mi · Quick Lube', '$64')}
  {hist('sparkplug', 'Spark plugs', '9 Oct · 46,900 mi', '$148')}
</div>
<div style="position:absolute;left:20px;top:716px" class="eb">September</div>
<div class="card rows" style="position:absolute;left:16px;right:16px;top:738px">
  {hist('tire', 'Tire rotation', '2 Sep · 46,120 mi', '$30')}
</div>
<div class="fade" style="height:110px"></div>
{tabs('car')}
''')

# ---------------------------------------------------------------- + sheet
def tile(obj, label, sub, big=False):
    return f'''<div style="background:#fff;border-radius:22px;padding:16px;height:{148 if big else 124}px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 1px 2px rgba(18,18,18,.04)">
  {O(obj, 54, 'margin:-4px 0 0 -4px')}<div><div class="b2" style="font-weight:650;white-space:nowrap">{label}</div><div class="cap m" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{sub}</div></div></div>'''

B['Plus'] = ('+ opened', f'''
<img src="render-Today.png" alt="" style="position:absolute;inset:0;width:390px;height:844px;filter:blur(3px)">
<div style="position:absolute;inset:0;background:rgba(18,18,18,.38)"></div>
<div style="position:absolute;left:8px;right:8px;bottom:8px;background:#F3F1EC;border-radius:36px;padding:10px 16px 16px">
  <div style="width:38px;height:5px;border-radius:3px;background:rgba(18,18,18,.16);margin:0 auto"></div>
  <div style="display:flex;justify-content:space-between;align-items:center;margin:14px 4px 16px">
    <h2 class="h2">Add to the record</h2><div class="round" style="width:34px;height:34px">{ico('close', 16, 2)}</div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
    {tile('wrench', 'Log a service', 'Oil, tires, brakes…')}
    {tile('fuel', 'Log fuel', 'Fill-up and price')}
    {tile('odometer', 'Update odometer', 'Now 48,210 mi')}
    {tile('documents', 'Add a document', 'Receipt, insurance…')}
  </div>
  <div class="eb" style="margin:20px 4px 8px">Quick log</div>
  <div style="display:flex;gap:8px;overflow:hidden">
    <span class="chip soft" style="height:36px;padding:0 12px 0 8px;font-size:14px;gap:6px;white-space:nowrap;flex:none">{O('oil', 22)}Oil change</span>
    <span class="chip soft" style="height:36px;padding:0 12px 0 8px;font-size:14px;gap:6px;white-space:nowrap;flex:none">{O('tire', 22)}Tire rotation</span>
    <span class="chip soft" style="height:36px;padding:0 12px 0 8px;font-size:14px;gap:6px;white-space:nowrap;flex:none">{O('wiper', 22)}Wiper blades</span>
  </div>
  <div style="height:12px"></div>
</div>
''')

# ---------------------------------------------------------------- Logged moment
B['Logged'] = ('Logged moment', f'''
<div style="position:absolute;left:0;right:0;top:150px;display:flex;justify-content:center">
  <div style="position:relative;width:220px;height:220px">
    <div style="position:absolute;inset:6px;border-radius:999px;background:#fff"></div>
    {O('oil', 170, 'position:absolute;left:25px;top:22px')}
    <div style="position:absolute;right:10px;bottom:16px;width:52px;height:52px;border-radius:999px;background:#2E9A58;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 5px #F3F1EC">{ico('tick', 26, 2.6).replace('currentColor', '#fff')}</div>
  </div>
</div>
<div style="position:absolute;left:24px;right:24px;top:410px;text-align:center">
  <div class="eb">Logged · 2 Nov · 48,210 mi</div>
  <h1 class="lt" style="margin-top:10px">Oil change logged.</h1>
  <div class="b1 m" style="margin-top:6px">That's 15 on the record for your CX-5.</div>
</div>
<div class="card" style="position:absolute;left:24px;right:24px;top:560px;display:grid;grid-template-columns:1fr 1fr;padding:18px 0">
  <div style="text-align:center"><div class="eb">Next at</div><div class="h3 num" style="margin-top:6px">54,210 mi</div></div>
  <div style="text-align:center;border-left:1px solid rgba(18,18,18,.07)"><div class="eb">Next by</div><div class="h3 num" style="margin-top:6px">May 2027</div></div>
</div>
<div style="position:absolute;left:24px;right:24px;bottom:40px">
  <a class="pill">Done</a>
  <a class="ghost" style="margin-top:4px">Undo</a>
</div>
''')

# ---------------------------------------------------------------- Welcome
B['Welcome'] = ('Welcome', f'''
<div style="position:absolute;left:0;right:0;top:76px;text-align:center"><span style="font-size:19px;font-weight:760;letter-spacing:-.4px">Wrenchy</span></div>
<img src="assets/c-suv.jpg" alt="" style="position:absolute;left:-10px;top:170px;width:410px">
<div style="position:absolute;left:24px;right:24px;top:470px">
  <div class="eb">Service records for your car</div>
  <h1 class="lt" style="margin-top:12px;font-size:38px;line-height:43px;letter-spacing:-1.2px">Never guess when your last oil change was.</h1>
</div>
<div style="position:absolute;left:24px;right:24px;bottom:40px">
  <a class="pill">Get started</a>
  <div class="cap m" style="text-align:center;margin-top:14px">No account. Nothing leaves your phone.</div>
</div>
''')

# ---------------------------------------------------------------- Onboarding: drive step
def opt(label, on=False):
    return f'<div class="opt{" on" if on else ""}"><span class="num">{label}</span><span class="radio"></span></div>'

B['Drive'] = ('Onboarding · distance', f'''
<div style="position:absolute;left:16px;right:20px;top:58px;display:flex;align-items:center;gap:14px">
  <div class="round">{ico('back', 20)}</div><div class="prog grow"><i style="width:44%"></i></div><span class="cap m mono num">4/9</span>
</div>
<div style="position:absolute;left:0;right:0;top:118px;display:flex;justify-content:center">{O('odometer', 128)}</div>
<div style="position:absolute;left:24px;right:24px;top:270px">
  <h1 class="lt" style="font-size:30px;line-height:36px">How far do you drive it?</h1>
  <div class="b2 m" style="margin-top:6px">Distance a year (mi). Roughly is fine.</div>
</div>
<div style="position:absolute;left:16px;right:16px;top:372px;display:flex;flex-direction:column;gap:8px">
  {opt('Under 5,000')}{opt('5,000 to 10,000', True)}{opt('10,000 to 15,000')}{opt('Over 15,000')}
</div>
<div style="position:absolute;left:24px;right:24px;top:660px;text-align:center" class="b2 m num">About <span style="color:#121212;font-weight:600">7,500 mi</span> by this time next year.</div>
<div style="position:absolute;left:24px;right:24px;bottom:40px"><a class="pill">Continue</a></div>
''')

# ---------------------------------------------------------------- Your car's look
def cartile(n, label, on=False):
    sel = 'box-shadow:inset 0 0 0 2px #121212;' if on else 'box-shadow:inset 0 0 0 1px rgba(18,18,18,.07);'
    return f'''<div style="border-radius:18px;{sel}padding:4px 4px 10px;text-align:center;position:relative">
  <img src="assets/c-{n}.jpg" alt="" style="width:100%;display:block;border-radius:14px">
  <div class="cap" style="font-weight:600;margin-top:2px">{label}</div>
  {'<span style="position:absolute;top:8px;right:8px;width:22px;height:22px;border-radius:999px;background:#121212;display:flex;align-items:center;justify-content:center">' + ico('tick', 14, 2.6).replace('currentColor', '#fff') + '</span>' if on else ''}</div>'''

def sw(c, on=False, border=False):
    b = 'box-shadow:inset 0 0 0 1px rgba(18,18,18,.15);' if border else ''
    ring = 'outline:2px solid #121212;outline-offset:3px;' if on else ''
    return f'<span style="width:34px;height:34px;border-radius:999px;background:{c};{b}{ring}flex:none"></span>'

B['CarLook'] = ("Your car's look", f'''
<div style="position:absolute;left:16px;right:20px;top:58px;display:flex;align-items:center;gap:14px">
  <div class="round">{ico('back', 20)}</div><div class="grow"></div><span class="b2 m" style="font-weight:600">Skip</span>
</div>
<div style="position:absolute;left:24px;right:24px;top:116px">
  <h1 class="lt" style="font-size:30px;line-height:36px">Which one looks like your CX-5?</h1>
  <div class="b2 m" style="margin-top:6px">It's the picture we'll show for it.</div>
</div>
<div class="card" style="position:absolute;left:16px;right:16px;top:540px;height:140px;background:#fff;display:flex;align-items:center;gap:6px;padding:0 18px 0 6px">
  <img src="assets/car-hero.png" alt="" style="width:190px;margin-top:6px">
  <div><div class="eb">Preview</div><div class="b1" style="font-weight:650;margin-top:6px">Deep blue SUV</div><div class="cap m" style="margin-top:2px">Change it any time in Garage.</div></div>
</div>
<a class="ghost" style="position:absolute;left:0;right:0;top:690px;color:#121212">Use a photo of my car instead</a>
<div style="position:absolute;left:16px;right:16px;top:226px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px">
  {cartile('sedan', 'Sedan')}{cartile('suv', 'SUV', True)}{cartile('hatchback', 'Hatchback')}{cartile('pickup', 'Pickup')}{cartile('minivan', 'Minivan')}{cartile('coupe', 'Coupe')}
</div>
<div style="position:absolute;left:24px;right:24px;top:470px">
  <div class="eb">Colour</div>
  <div style="display:flex;gap:12px;margin-top:12px">{sw('#F4F4F2', border=True)}{sw('#B9BCC0')}{sw('#5E6166')}{sw('#151618')}{sw('#1F4AA0', True)}{sw('#A3202A')}{sw('#2F5D46')}{sw('#C8B79A')}</div>
</div>
<div style="position:absolute;left:24px;right:24px;bottom:40px"><a class="pill">Continue</a></div>
''')

# ---------------------------------------------------------------- Paywall
def plan(name, billed, per, badge='', on=False):
    sel = 'box-shadow:inset 0 0 0 2px #121212;' if on else ''
    bd = f'<span class="chip ink" style="font-family:DM Mono,monospace;font-size:10px;letter-spacing:.08em;height:20px;padding:0 7px">{badge}</span>' if badge else ''
    return f'''<div style="height:62px;border-radius:18px;background:#fff;{sel}display:flex;align-items:center;gap:12px;padding:0 16px">
  <span class="radio" style="{'border:7px solid #121212;' if on else ''}width:22px;height:22px;border-radius:999px;{'' if on else 'border:1.5px solid rgba(18,18,18,.22);'}flex:none"></span>
  <span class="grow"><span style="display:flex;align-items:center;gap:8px"><span class="b1" style="font-weight:650">{name}</span>{bd}</span><span class="cap m num" style="white-space:nowrap">{billed}</span></span>
  <span class="b2 m num">{per}</span></div>'''

def point(title, sub, lit=False):
    dot = '#121212' if lit else '#F3F1EC'
    br = 'none' if lit else '1.5px solid rgba(18,18,18,.3)'
    return f'''<div style="position:relative;padding:0 0 16px 28px">
  <span style="position:absolute;left:0;top:5px;width:12px;height:12px;border-radius:999px;background:{dot};border:{br}"></span>
  <div class="b1" style="font-weight:{650 if lit else 600}">{title}</div><div class="cap m num" style="margin-top:2px">{sub}</div></div>'''

B['Paywall'] = ('Main paywall', f'''
<div style="position:absolute;right:16px;top:58px"><div class="round" style="width:34px;height:34px">{ico('close', 16, 2)}</div></div>
<img src="assets/car-hero.png" alt="Your car" style="position:absolute;left:92px;top:70px;width:206px">
<div style="position:absolute;left:24px;right:24px;top:212px">
  <h1 class="lt">Wrenchy Pro</h1>
</div>
<div style="position:absolute;left:24px;right:24px;top:270px">
  <div style="position:absolute;left:5px;top:12px;bottom:28px;width:2px;background:rgba(18,18,18,.12)"></div>
  {point('Mazda CX-5 on record', '4 services tracked, by date and by distance', True)}
  {point('1 service overdue today', 'Next warning 11 Nov')}
  {point('A reminder before each service', 'On the day it comes due, and never a nag.')}
</div>
<div style="position:absolute;left:16px;right:16px;top:462px;display:flex;flex-direction:column;gap:8px">
  {plan('Yearly', '[YEARLY PRICE] per year', '[WK]/wk', 'SAVE [PCT]%', True)}
  {plan('Monthly', '[MONTHLY PRICE] per month', '[WK]/wk')}
  {plan('Weekly', '[WEEKLY PRICE] per week', '')}
</div>
<div style="position:absolute;left:16px;right:16px;bottom:30px">
  <a class="pill">Continue with yearly</a>
  <div class="cap m num" style="text-align:center;margin-top:10px">Renews at [YEARLY PRICE] per year. Cancel anytime.</div>
  <div class="cap m" style="display:flex;justify-content:center;gap:18px;margin-top:6px"><span>Restore</span><span>Terms</span><span>Privacy</span></div>
</div>
''')

only = sys.argv[1:]
for k, (title, body) in B.items():
    if only and k not in only: continue
    open(os.path.join(OUT, k + '.dc.html'), 'w').write(page(title, body))
print('built', len(B))
