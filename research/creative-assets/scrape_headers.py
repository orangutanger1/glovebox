#!/usr/bin/env python3
"""Pull iOS 27 product page headers ("uber") from public apps.apple.com pages.

usage: scrape_headers.py <ids.json> <outdir>
ids.json: [{"id": 570060128, "name": "...", "src": "..."}]. Writes <outdir>/headers.json
and <outdir>/img/<id>.jpg (1920 wide) for every app that has a header image.
"""
import json, re, sys, time, urllib.request
from pathlib import Path

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Safari/605.1.15'


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30).read()


def uber(html):
    i = html.find('"uber":{')
    if i < 0:
        return None
    j, depth = i + 7, 0
    for k in range(j, len(html)):  # walk to the matching brace
        depth += {'{': 1, '}': -1}.get(html[k], 0)
        if depth == 0:
            return json.loads(html[j:k + 1])


def main():
    apps, out = json.load(open(sys.argv[1])), Path(sys.argv[2])
    (out / 'img').mkdir(parents=True, exist_ok=True)
    prev = {r['id']: r for r in json.load(open(out / 'headers.json'))} if (out / 'headers.json').exists() else {}
    res = []
    for a in apps:
        if a['id'] in prev:
            res.append(prev[a['id']]); continue
        r = dict(a)
        try:
            html = get(f"https://apps.apple.com/us/app/id{a['id']}").decode()
            u = uber(html)
            r['has_header'] = bool(u)
            if u:
                art = u.get('artwork') or {}
                r['style'] = u.get('style')
                r['size'] = [art.get('width'), art.get('height')]
                r['video'] = bool(u.get('video')) or '"Video"' in json.dumps(u)
                r['template'] = art.get('template')
                if art.get('template'):
                    url = art['template'].replace('{w}', '1920').replace('{h}', str(round(1920 * art['height'] / art['width']))).replace('{c}', 'bb').replace('{f}', 'jpg')
                    (out / 'img' / f"{a['id']}.jpg").write_bytes(get(url))
                r['uber'] = u
        except Exception as e:
            r['error'] = str(e)[:200]
        print(a['id'], a.get('name', '')[:30], r.get('has_header'), r.get('error', ''), flush=True)
        res.append(r)
        json.dump(res, open(out / 'headers.json', 'w'), indent=1)
        time.sleep(0.7)


if __name__ == '__main__':
    main()
