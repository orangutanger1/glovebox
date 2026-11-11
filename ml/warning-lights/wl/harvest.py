"""Find freely licensed instrument-cluster photos for the held-out test set.

Sources (no API keys):
  - Wikimedia Commons API: full-text search in the File namespace, and category members.
  - Openverse API (api.openverse.org), which indexes Flickr and others with licence, creator and
    source page.

Only CC0, public domain, CC BY and CC BY-SA pass; NC, ND, GFDL-only, "all rights reserved" and
unknown licences are rejected here, in code, whatever the API was asked for. Downloads are
untrusted: `download` only decodes them with Pillow and re-encodes a JPEG into raw/testset/.
Scripts that read raw/ run with `python -I`.
"""

from __future__ import annotations

import html
import io
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

UA = {"User-Agent": "wrenchy-ml-dataset/1.0 (https://wrenchyapp.com; held-out test set, low volume)"}
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
DELAY_S = 2.0

Fetch = Callable[[str, dict], dict]


@dataclass
class Candidate:
    url: str  # the image file (or a sized thumbnail of it)
    licence: str  # canonical, e.g. "CC BY-SA 4.0", "CC0", "Public Domain"
    author: str
    title: str
    page: str = ""  # human page with the licence (Commons file page, Flickr photo page)
    source: str = ""  # commons | openverse:<provider>
    width: int = 0
    height: int = 0
    make: str = ""
    extra: dict = field(default_factory=dict)


# ---- licences ---------------------------------------------------------------------------------

_BAD = re.compile(r"\b(nc|nd|noncommercial|non-commercial|noderiv|noderivatives|no derivatives)\b", re.I)


def normalise_licence(name: str | None, version: str = "") -> str | None:
    """Commons LicenseShortName / Openverse license (+ license_version) -> canonical name, or None
    if it is not CC0, public domain, CC BY or CC BY-SA."""
    if not name:
        return None
    s = str(name).strip()
    low = s.lower().replace("_", "-")
    if _BAD.search(low.replace("-", " ")) or re.search(r"by-(nc|nd)", low):
        return None
    if low in ("cc0", "cc-zero", "cc0 1.0", "cc0-1.0", "cc zero") or low.startswith("cc0"):
        return "CC0"
    if low in ("pdm", "public domain", "pd", "public domain mark") or low.startswith("pd-") or low.startswith("pd "):
        return "Public Domain"
    m = re.fullmatch(r"(?:cc[ -])?by(-sa)?(?:[ -](\d\.\d))?(?:[ -].*)?", low)
    if m:
        ver = m.group(2) or (version or "").strip()
        kind = "CC BY-SA" if m.group(1) else "CC BY"
        return f"{kind} {ver}".strip()
    return None


def licence_key(canonical: str) -> str:
    """Canonical licence -> filter key: cc0 (CC0 and public domain), by, by-sa."""
    if canonical in ("CC0", "Public Domain"):
        return "cc0"
    return "by-sa" if canonical.startswith("CC BY-SA") else "by"


# ---- makes ------------------------------------------------------------------------------------

MAKES = ["Alfa Romeo", "Aston Martin", "Audi", "BMW", "Buick", "BYD", "Cadillac", "Chevrolet", "Chrysler",
         "Citroën", "Dacia", "Daewoo", "Daihatsu", "Dodge", "Fiat", "Ford", "Geely", "GMC", "Holden", "Honda",
         "Hyundai", "Infiniti", "Isuzu", "Jaguar", "Jeep", "Kia", "Lada", "Lancia", "Land Rover", "Lexus",
         "Lincoln", "Mahindra", "Maruti", "Mazda", "Mercedes-Benz", "Mini", "Mitsubishi", "Nissan", "Opel",
         "Peugeot", "Pontiac", "Porsche", "Proton", "Renault", "Rover", "Saab", "SEAT", "Škoda", "Smart",
         "SsangYong", "Subaru", "Suzuki", "Tata", "Tesla", "Toyota", "Vauxhall", "Volkswagen", "Volvo",
         "Wartburg", "Trabant", "MG", "Saturn", "Scion", "Acura", "Ram", "Genesis", "Cupra", "Polestar",
         "Iveco", "MAN", "Scania", "DAF", "Setra", "Hino", "Freightliner"]
_ALIASES = {"vw": "Volkswagen", "mercedes": "Mercedes-Benz", "merc": "Mercedes-Benz", "benz": "Mercedes-Benz",
            "skoda": "Škoda", "citroen": "Citroën", "chevy": "Chevrolet", "range rover": "Land Rover",
            "landrover": "Land Rover", "alfa": "Alfa Romeo", "mini cooper": "Mini", "golf": "Volkswagen",
            "passat": "Volkswagen", "corolla": "Toyota", "prius": "Toyota", "civic": "Honda", "camry": "Toyota"}


def guess_make(text: str) -> str:
    """First make named in a title/description ('' if none)."""
    t = " " + re.sub(r"[_\-]+", " ", text or "").lower() + " "
    best = (10**9, "")
    for m in MAKES:
        for key in {m.lower(), m.lower().replace("-", " "), m.lower().replace("ë", "e").replace("š", "s")}:
            i = t.find(" " + key + " ")
            if i < 0:
                i = t.find(" " + key + "s ")  # plural ("Hondas")
            if 0 <= i < best[0]:
                best = (i, m)
    for k, m in _ALIASES.items():
        i = t.find(" " + k + " ")
        if 0 <= i < best[0]:
            best = (i, m)
    return best[1]


# ---- fetching ---------------------------------------------------------------------------------

def default_fetch(url: str, params: dict) -> dict:
    import requests

    for attempt in range(4):
        r = requests.get(url, params=params, headers=UA, timeout=60)
        if r.status_code in (429, 503):
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        time.sleep(DELAY_S)
        return r.json()
    r.raise_for_status()
    return {}


def _strip_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _commons_candidates(resp: dict, keys: set[str], width: int) -> list[Candidate]:
    out = []
    pages = (resp.get("query") or {}).get("pages") or {}
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        info = (p.get("imageinfo") or [None])[0]
        if not info:
            continue
        meta = info.get("extmetadata") or {}
        lic = normalise_licence((meta.get("LicenseShortName") or {}).get("value"))
        if lic is None or licence_key(lic) not in keys:
            continue
        title = p["title"].split(":", 1)[1] if ":" in p["title"] else p["title"]
        if not re.search(r"\.(jpe?g|png|webp|tiff?)$", title, re.I):
            continue
        author = _strip_html((meta.get("Artist") or {}).get("value", "")) or "unknown (see page)"
        desc = _strip_html((meta.get("ImageDescription") or {}).get("value", ""))
        out.append(Candidate(url=info.get("thumburl") or info["url"], licence=lic, author=author, title=title,
                             page=info.get("descriptionurl", ""), source="commons",
                             width=int(info.get("width") or 0), height=int(info.get("height") or 0),
                             make=guess_make(title) or guess_make(desc), extra={"original": info.get("url", "")}))
    return out


def _openverse_candidates(resp: dict, keys: set[str]) -> list[Candidate]:
    out = []
    for r in resp.get("results") or []:
        lic = normalise_licence(r.get("license"), r.get("license_version") or "")
        if lic is None or licence_key(lic) not in keys:
            continue
        title = (r.get("title") or "").strip() or f"openverse {r.get('id')}"
        out.append(Candidate(url=r.get("url", ""), licence=lic, author=(r.get("creator") or "").strip() or "unknown",
                             title=title, page=r.get("foreign_landing_url") or "",
                             source=f"openverse:{r.get('source') or r.get('provider') or ''}",
                             width=int(r.get("width") or 0), height=int(r.get("height") or 0),
                             make=guess_make(title + " " + " ".join(t.get("name", "") for t in r.get("tags") or [])),
                             extra={"openverse_id": r.get("id")}))
    return out


_COMMONS_PROPS = {"prop": "imageinfo", "iiprop": "url|extmetadata|size",
                  "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription", "format": "json"}


def harvest(query: str, licences=("cc0", "by", "by-sa"), source: str = "commons", limit: int = 50,
            fetch: Fetch | None = None, width: int = 1600, offset: int = 0) -> list[Candidate]:
    """Search one source; return only candidates whose licence key is in `licences`
    (cc0 covers CC0 and public domain; NC/ND/unknown are never returned)."""
    fetch = fetch or default_fetch
    keys = set(licences)
    if source == "commons":
        params = {"action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": 6,
                  "gsrlimit": min(limit, 50), "gsroffset": offset, "iiurlwidth": width, **_COMMONS_PROPS}
        return _commons_candidates(fetch(COMMONS_API, params), keys, width)
    if source == "openverse":
        lic = ",".join(sorted({"cc0": "cc0,pdm", "by": "by", "by-sa": "by-sa"}[k] for k in keys))
        params = {"q": query, "license": lic, "page_size": min(limit, 20), "page": 1 + offset // 20,
                  "mature": "false"}
        return _openverse_candidates(fetch(OPENVERSE_API, params), keys)
    raise ValueError(f"unknown source {source!r}")


def harvest_category(category: str, licences=("cc0", "by", "by-sa"), limit: int = 500, fetch: Fetch | None = None,
                     width: int = 1600) -> list[Candidate]:
    """Files directly in a Commons category (no recursion), following continuation up to `limit`."""
    fetch = fetch or default_fetch
    keys = set(licences)
    out: list[Candidate] = []
    cont: dict = {}
    while len(out) < limit:
        params = {"action": "query", "generator": "categorymembers", "gcmtitle": f"Category:{category}",
                  "gcmtype": "file", "gcmlimit": 50, "iiurlwidth": width, **_COMMONS_PROPS, **cont}
        resp = fetch(COMMONS_API, params)
        out += _commons_candidates(resp, keys, width)
        if "continue" not in resp:
            break
        cont = {k: v for k, v in resp["continue"].items()}
    return out[:limit]


def download(c: Candidate, dst: Path, max_side: int = 1600) -> tuple[int, int]:
    """Fetch, decode with Pillow, re-encode as JPEG (<= max_side). Returns the saved size."""
    import requests
    from PIL import Image

    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        r = requests.get(c.url, headers=UA, timeout=120)
        if r.status_code in (429, 503):
            time.sleep(15 * (attempt + 1))
            continue
        r.raise_for_status()
        break
    data = r.content
    if len(data) > 60_000_000:
        raise ValueError("download too large")
    Image.MAX_IMAGE_PIXELS = 200_000_000
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        im.save(dst, quality=93)
        size = im.size
    time.sleep(DELAY_S)
    return size
