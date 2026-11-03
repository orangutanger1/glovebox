"""Replace one ref with a chosen Commons file. usage: fixref.py id 'File name.jpg' [...]"""
import json, re, sys, time, urllib.request, urllib.parse
UA = {"User-Agent": "wrenchy-design-research/1.0 (tashany@gmail.com)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
out = json.load(open('refs.json'))
a = sys.argv[1:]
for cid, f in zip(a[::2], a[1::2]):
    open(f'refs/{cid}.jpg', 'wb').write(get("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(f) + "?width=800").read())
    m = json.load(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "titles": "File:" + f, "prop": "imageinfo", "iiprop": "extmetadata", "format": "json"})))
    em = list(m["query"]["pages"].values())[0]["imageinfo"][0]["extmetadata"]
    out[cid] = {"file": f, "artist": re.sub('<[^>]+>', '', em.get("Artist", {}).get("value", "?")).strip(), "license": em.get("LicenseShortName", {}).get("value")}
    print(cid, out[cid]); time.sleep(2)
json.dump(out, open('refs.json', 'w'), indent=1)
