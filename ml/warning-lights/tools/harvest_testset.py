"""Collect test-set candidates (metadata only) from Wikimedia Commons and Openverse (Flickr).

    .venv/bin/python -I tools/harvest_testset.py collect      # -> raw/testset/candidates.jsonl
    .venv/bin/python -I tools/harvest_testset.py thumbs       # small triage thumbnails -> raw/testset/thumbs/
    .venv/bin/python -I tools/harvest_testset.py sheets       # triage contact sheets -> runs/testset/triage_*.jpg
    .venv/bin/python -I tools/harvest_testset.py fetch ID...  # full images (<= 1600 px) -> raw/testset/<id>.jpg

Licences are filtered in wl/harvest.py (CC0 / PD / CC BY / CC BY-SA only). Yields per query are
written to runs/testset/harvest_yields.json. Polite: one request at a time, >= 1 s apart.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from wl.harvest import Candidate, default_fetch, harvest, harvest_category  # noqa: E402

RAW = HERE / "raw" / "testset"
RUNS = HERE / "runs" / "testset"
CANDS = RAW / "candidates.jsonl"

SEARCHES = [
    "instrument cluster warning lights", "dashboard warning lights", "warning light dashboard",
    "bulb check dashboard", "dashboard lights ignition", "instrument cluster ignition on",
    "check engine light", "engine warning light", "oil pressure warning light", "battery warning light",
    "airbag warning light", "ABS warning light", "brake warning light", "tire pressure warning light",
    "warning lights on", "dash lights", "idiot lights", "dashboard christmas tree", "dashboard all lights",
    "instrument cluster", "instrument panel car lights", "Kombiinstrument", "Kontrollleuchten",
    "Warnleuchte", "Kombiinstrument Kontrollleuchten", "tableau de bord voyants", "cuadro de instrumentos",
    "speedometer warning lights", "car dashboard night", "gauge cluster", "dashboard cluster lit",
    "service light dashboard", "seatbelt warning light", "glow plug light", "traction control light",
]
# Openverse limits anonymous use; keep this list shorter than SEARCHES.
OV_SEARCHES = [
    "dashboard warning lights", "warning lights", "check engine light", "bulb check", "instrument cluster",
    "dash lights", "idiot lights", "engine light", "oil light", "battery light", "airbag light", "abs light",
    "brake light dashboard", "tire pressure light", "dashboard lights", "gauge cluster", "dashboard",
    "instrument panel", "warning light", "christmas tree dashboard", "cluster lights", "dash warning",
    "kombiinstrument", "service engine soon", "traction control light", "seatbelt light", "low fuel light",
    # round 2 (2026-11-12): a fresh check set after the first test set was used to pick inference settings
    "engine light on", "check engine light on", "warning light on", "dashboard warning light", "car warning light",
    "oil pressure light", "battery warning", "coolant light", "temperature warning light", "overheating dashboard",
    "airbag warning", "seat belt warning", "parking brake light", "brake warning", "power steering light",
    "abs warning light", "tpms light", "low tire pressure light", "dashboard error", "car trouble light",
    "motorkontrollleuchte", "kontrollleuchte", "warnleuchte", "voyant moteur", "spia motore", "testigo motor",
    "cluster bulb check", "ignition dashboard lights", "dashboard startup", "car dashboard lights on",
]
# Round 3 (2026-11-12): a third fresh set, after the second was used to design the crop pass. Deeper pages of
# queries that were still all-new at page 3, plus languages not searched before.
OV_DEEP = ["dash lights", "idiot lights", "oil light", "battery light", "abs light", "instrument panel",
           "service engine soon", "dashboard error", "check engine light on", "engine light on", "warning light on",
           "bulb check", "cluster lights", "instrument cluster"]
OV_SEARCHES_3 = ["spie cruscotto", "cruscotto spie accese", "kontrolki deska rozdzielcza", "dashboard lampjes",
                 "waarschuwingslampje", "varningslampa", "luzes painel carro", "luz de avería", "testigos encendidos",
                 "警告灯", "メーター 警告灯", "계기판 경고등", "Armaturenbrett Warnleuchten", "voyants allumés",
                 "car dashboard warning", "dashboard light came on", "my car dashboard", "car problem dashboard",
                 "dashboard at night car", "speedometer lights", "odometer warning", "tachometer lights"]
CATEGORY_ROOTS = ["Automobile dashboards by brand", "Automobile dashboards", "Dashboard icons", "Warning lights",
                  "Instrument clusters of automobiles", "Automobile instrument clusters", "Speedometers"]
# Commons cluster photos used as synthetic backgrounds (art/index.yaml photos): never in test.
EXCLUDE_TITLES = {"Instrument Cluster and Dashboard of Honda Fit 2009.jpg", "Setra S 431 DT kombiinstrument.jpg",
                  "Volkswagen Passat Variant B6 (2010) – instrument cluster.jpg", "BMW 320i Walke Instrumententafel.jpg",
                  "BMW 320i Walke Instrumententafel II.jpg"}
TITLE_HINT = re.compile(r"(cluster|kombi|instrument|dash|tacho|speedo|gauge|cockpit|warn|light|lamp|leuchte|"
                        r"voyant|testigo|spia|bulb|engine|interior|innenraum|tableau|odometer|binnacle)", re.I)


STRICT_HINT = re.compile(r"(cluster|kombi|instrument|dash|tacho|speedo|gauge|cockpit|warning light|leuchte|voyant|testigo|"
                         r"bulb|odometer|binnacle|check engine|tableau|armaturen)", re.I)
NOT_CAR = re.compile(r"(helicopter|aircraft|airplane|aeroplane|boeing|airbus|cessna|\bmil mi|locomotive|\btrain\b|"
                     r"\bship\b|boat|\bsts|nasa|tell-tale heart|poe|ballet|dance|museum of flight|tank\b|tractor)", re.I)


def relevant(c: dict) -> bool:
    """Cheap title screen before anyone looks at thumbnails (Commons full-text search is noisy)."""
    if NOT_CAR.search(c["title"]):
        return False
    years = [int(y) for y in re.findall(r"\b(19[0-9]{2}|20[0-4][0-9])\b", c["title"])]
    if years and max(years) < 1985:  # older cars: few symbol lamps, rarely photographed lit
        return False
    if c.get("found_by", "") == "commons category: Dashboard icons":  # drawn icons, not photos
        return False
    if c.get("found_by", "").startswith("commons search"):
        return bool(STRICT_HINT.search(c["title"]))
    return True


MIN_SCORE, MAX_SCORE = 5.0, 400.0  # triage skips thumbs with ~no bright saturated spots, or flat colour graphics


def _cid(c: dict) -> str:
    return hashlib.sha1((c["page"] or c["url"]).encode()).hexdigest()[:10]


def load_cands() -> dict[str, dict]:
    out = {}
    if CANDS.exists():
        for line in CANDS.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                out[d["id"]] = d
    return out


def save_cands(cands: dict[str, dict]) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    tmp = CANDS.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cands.values()), encoding="utf-8")
    tmp.replace(CANDS)


def _subcats(cat: str) -> list[str]:
    r = default_fetch("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "list": "categorymembers", "cmtitle": f"Category:{cat}", "cmtype": "subcat",
        "cmlimit": 500, "format": "json"})
    return [m["title"].split(":", 1)[1] for m in r.get("query", {}).get("categorymembers", [])]


def collect(parts=("search", "categories", "openverse")) -> None:
    cands = load_cands()
    yields: dict = json.loads((RUNS / "harvest_yields.json").read_text()) if (RUNS / "harvest_yields.json").exists() else {}

    def add(key: str, got: list[Candidate], hint: bool) -> None:
        new = 0
        for c in got:
            if c.title in EXCLUDE_TITLES:
                continue
            if hint and not TITLE_HINT.search(c.title):
                continue
            d = asdict(c)
            d["id"] = _cid(d)
            d["found_by"] = key
            if d["id"] not in cands:
                cands[d["id"]] = d
                new += 1
        yields[key] = {"returned": len(got), "new": new}
        print(f"{key}: {len(got)} returned, {new} new (total {len(cands)})", flush=True)

    for q in SEARCHES if "search" in parts else []:
        key = f"commons search: {q}"
        if key in yields:
            continue
        got = []
        for off in (0, 50):
            try:
                got += harvest(q, source="commons", limit=50, offset=off, width=1920)
            except Exception as e:  # noqa: BLE001
                print(f"{key}: {e}")
        add(key, got, hint=False)
        save_cands(cands)
    # brand dashboard categories, one level of model subcategories
    seen_cats: set[str] = set()
    todo = [(c, 0) for c in CATEGORY_ROOTS] if "categories" in parts else []
    while todo:
        cat, depth = todo.pop(0)
        if cat in seen_cats:
            continue
        seen_cats.add(cat)
        key = f"commons category: {cat}"
        try:
            if depth < 2:
                todo += [(s, depth + 1) for s in _subcats(cat) if "SVG" not in s and "by decade" not in s]
            if key in yields:
                continue
            got = harvest_category(cat, limit=400, width=1920)
        except Exception as e:  # noqa: BLE001
            print(f"{key}: {e}")
            continue
        add(key, got, hint=depth > 0 and "dashboards" not in cat.lower())
        save_cands(cands)
    for q in OV_SEARCHES:
        key = f"openverse: {q}"
        if key in yields:
            continue
        got = []
        for page in range(3):
            try:
                got += harvest(q, source="openverse", limit=20, offset=20 * page)
            except Exception as e:  # noqa: BLE001
                print(f"{key} page {page}: {e}")
                time.sleep(5)
        add(key, got, hint=False)
        save_cands(cands)
        (RUNS / "harvest_yields.json").write_text(json.dumps(yields, indent=1), encoding="utf-8")
    for key, q, pages in ([(f"openverse deep: {q}", q, range(3, 9)) for q in OV_DEEP]
                          + [(f"openverse: {q}", q, range(5)) for q in OV_SEARCHES_3]) if "round3" in parts else []:
        if key in yields:
            continue
        got = []
        for page in pages:
            try:
                got += harvest(q, source="openverse", limit=20, offset=20 * page)
            except Exception as e:  # noqa: BLE001
                print(f"{key} page {page}: {e}")
                time.sleep(5)
        add(key, got, hint=False)
        save_cands(cands)
        (RUNS / "harvest_yields.json").write_text(json.dumps(yields, indent=1), encoding="utf-8")
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / "harvest_yields.json").write_text(json.dumps(yields, indent=1), encoding="utf-8")
    print(f"collect: {len(cands)} candidates")


def _thumb_url(c: dict, px: int = 330) -> str:
    u = c["url"]
    if "upload.wikimedia.org" in u and "/thumb/" in u:
        return re.sub(r"/\d+px-", f"/{px}px-", u)
    if "staticflickr.com" in u:
        return re.sub(r"(_[a-z])?\.jpg$", "_n.jpg", u)  # 320 px
    return u


def thumbs(only: str = "") -> None:
    import io

    import requests
    from PIL import Image

    from wl.harvest import UA

    out = RAW / "thumbs"
    out.mkdir(parents=True, exist_ok=True)
    cands = load_cands()
    failed_p = RAW / "thumb_failed.json"
    failed = json.loads(failed_p.read_text()) if failed_p.exists() else {}
    for i, c in enumerate(cands.values()):
        dst = out / f"{c['id']}.jpg"
        if dst.exists() or c["id"] in failed or not relevant(c) or not c["found_by"].startswith(only):
            continue
        try:
            r = requests.get(_thumb_url(c), headers=UA, timeout=60)
            if r.status_code == 429:
                time.sleep(30)
                r = requests.get(_thumb_url(c), headers=UA, timeout=60)
            r.raise_for_status()
            with Image.open(io.BytesIO(r.content)) as im:
                im = im.convert("RGB")
                im.thumbnail((360, 360))
                im.save(dst, quality=85)
        except Exception as e:  # noqa: BLE001
            print(f"thumb {c['id']}: {e}")
            failed[c["id"]] = str(e)[:100]
            failed_p.write_text(json.dumps(failed), encoding="utf-8")
        time.sleep(0.5)
        if i % 50 == 0:
            print(f"thumbs: {i}/{len(cands)}", flush=True)


def lit_score(path) -> float:
    """Rough 'lit lamps' score of a thumbnail: share of small, bright, saturated red/amber/green/blue
    spots against a darker surround. Only used to order triage sheets; a person still decides."""
    import numpy as np
    from PIL import Image, ImageFilter

    with Image.open(path) as im:
        im = im.convert("RGB")
        hsv = np.asarray(im.convert("HSV"), dtype=np.float32) / 255.0
        blur = np.asarray(im.convert("L").filter(ImageFilter.BoxBlur(12)), dtype=np.float32) / 255.0
    h, s_, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lamp = (v > 0.55) & (s_ > 0.45) & ((h < 0.17) | (h > 0.9) | ((h > 0.22) & (h < 0.72)))
    contrast = (v - blur) > 0.15
    return float((lamp & contrast).mean() * 1000) + float(lamp.mean() * 100 * (blur.mean() < 0.35))


def score() -> None:
    cands = load_cands()
    out = {}
    for c in cands.values():
        p = RAW / "thumbs" / f"{c['id']}.jpg"
        if p.exists():
            out[c["id"]] = round(lit_score(p), 3)
    (RAW / "scores.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"score: {len(out)} thumbs scored")


def sheets(ids: list[str] | None = None) -> None:
    from PIL import Image, ImageDraw

    cands = load_cands()
    tri_p = RAW / "triage.json"  # id -> verdict, written while looking at the sheets
    seen = json.loads(tri_p.read_text()) if tri_p.exists() else {}
    todo = [c for c in cands.values() if (RAW / "thumbs" / f"{c['id']}.jpg").exists() and c["id"] not in seen
            and relevant(c)]
    sc_p = RAW / "scores.json"
    if sc_p.exists():
        sc = json.loads(sc_p.read_text())
        todo = sorted([c for c in todo if MIN_SCORE <= sc.get(c["id"], 99) <= MAX_SCORE], key=lambda c: -sc.get(c["id"], 99))
    if ids:
        todo = [cands[i] for i in ids]
    RUNS.mkdir(parents=True, exist_ok=True)
    T, cols, per = 300, 5, 20
    for p in range(0, len(todo), per):
        chunk = todo[p:p + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * T, rows * (T + 16)), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        for k, c in enumerate(chunk):
            with Image.open(RAW / "thumbs" / f"{c['id']}.jpg") as im:
                im.thumbnail((T - 4, T - 4))
                x, y = (k % cols) * T, (k // cols) * (T + 16)
                sheet.paste(im, (x + 2, y + 16))
            d.text((x + 3, y + 2), f"{k}:{c['id']}", fill=(200, 0, 0))
        sheet.save(RUNS / f"triage_{p // per:03d}.jpg", quality=85)
        (RUNS / f"triage_{p // per:03d}.txt").write_text("\n".join(c["id"] for c in chunk), encoding="utf-8")
    print(f"sheets: {len(todo)} thumbs on {(len(todo) + per - 1) // per} sheets")


def fetch(ids: list[str]) -> None:
    from wl.harvest import download

    cands = load_cands()
    for i in ids:
        c = cands[i]
        dst = RAW / f"{i}.jpg"
        if dst.exists():
            continue
        try:
            w, h = download(Candidate(**{k: c[k] for k in Candidate.__dataclass_fields__}), dst)
            print(f"fetch {i}: {w}x{h}")
        except Exception as e:  # noqa: BLE001
            print(f"fetch {i}: FAILED {e}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "collect"
    if cmd == "collect":
        collect(tuple(sys.argv[2:]) or ("search", "categories", "openverse"))
    elif cmd == "thumbs":
        thumbs(sys.argv[2] if len(sys.argv) > 2 else "")
    elif cmd == "score":
        score()
    elif cmd == "sheets":
        sheets(sys.argv[2:] or None)
    elif cmd == "fetch":
        fetch(sys.argv[2:])
