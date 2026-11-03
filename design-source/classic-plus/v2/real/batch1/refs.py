"""Fetch one real Wikimedia Commons photo per model-generation (for checking only). Writes refs/<id>.jpg + refs.json"""
import json, re, sys, os, time, urllib.request, urllib.parse
sys.path.insert(0, '.'); import list as L
UA = {"User-Agent": "wrenchy-design-research/1.0 (tashany@gmail.com)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
def sq(s): return re.sub(r'[^a-z0-9]', '', s.lower())
out = json.load(open('refs.json')) if os.path.exists('refs.json') else {}
BAD = ('rear', 'interior', 'engine', 'dashboard', 'cockpit', 'wheel', 'badge', 'logo', 'trunk', 'seat', 'concept', 'race', 'police', 'taillight', 'grille', 'headlight', 'side')
for cid, make, model, y0, y1, body, label in L.CARS:
    if cid in out and os.path.exists(f'refs/{cid}.jpg'): continue
    rep = int(re.match(r'(\d{4})', label).group(1)); pick = None
    for q in [f"{rep} {make} {model} front", f"{make} {model} {rep}", f"{make} {model} front"]:
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "srnamespace": 6, "srlimit": 25, "format": "json"})
        for t in [s["title"] for s in json.load(get(u))["query"]["search"]]:
            tl = t.lower(); ys = [int(y) for y in re.findall(r'(?<!\d)(20[01]\d|202\d)(?!\d)', t)]
            if sq(model) not in sq(t) or any(b in tl for b in BAD) or not tl.endswith(('.jpg', '.jpeg', '.png')): continue
            if not ys or not any(y0 <= y <= y1 for y in ys[:1]): continue
            pick = t; break
        if pick: break
        time.sleep(0.3)
    if not pick: print(cid, 'NO REF'); continue
    f = pick[5:]
    open(f'refs/{cid}.jpg', 'wb').write(get("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(f) + "?width=800").read())
    m = json.load(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "titles": pick, "prop": "imageinfo", "iiprop": "extmetadata", "format": "json"})))
    em = list(m["query"]["pages"].values())[0]["imageinfo"][0]["extmetadata"]
    out[cid] = {"file": f, "artist": re.sub('<[^>]+>', '', em.get("Artist", {}).get("value", "?")).strip(), "license": em.get("LicenseShortName", {}).get("value")}
    print(cid, '->', f[:70]); time.sleep(0.3)
json.dump(out, open('refs.json', 'w'), indent=1)
