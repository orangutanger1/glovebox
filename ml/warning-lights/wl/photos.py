"""Background photos: freely licensed instrument-cluster photos from Wikimedia Commons.

They are listed in art/ART_LICENCES.csv (file = photos/<name>.jpg, source_url = the
Commons file page) but not committed: `run.py synth --fetch-photos` downloads each
as a <= 1280 px thumbnail into raw/photos/. Each was checked by eye to show no lit
warning light (unlit symbols are fine: they are ghosts the model must ignore).
Downloads are untrusted: they are only opened through Pillow, and kept only if
they decode as an image. Synthesis works without them (procedural clusters only).
"""

from __future__ import annotations

import time
import urllib.parse
from pathlib import Path

from .backgrounds import photo_list
from .symbols import ART_DIR

UA = {"User-Agent": "wrenchy-ml/0.1 (https://wrenchyapp.com; ml data prep)"}
API = "https://commons.wikimedia.org/w/api.php"


def _local(raw_photos: Path, row: dict) -> Path:
    return Path(raw_photos) / Path(row["file"]).name


def fetch_photos(raw_photos: Path, width: int = 1280) -> int:
    import io

    import requests
    from PIL import Image

    raw_photos = Path(raw_photos)
    raw_photos.mkdir(parents=True, exist_ok=True)
    n = 0
    for row in photo_list(ART_DIR):
        dst = _local(raw_photos, row)
        if dst.exists():
            continue
        title = urllib.parse.unquote(row["source_url"].rsplit("/wiki/", 1)[1]).replace("_", " ")
        r = requests.get(API, headers=UA, timeout=60, params={
            "action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url",
            "iiurlwidth": width, "format": "json"}).json()
        info = next(iter(r["query"]["pages"].values()))["imageinfo"][0]
        url = info.get("thumburl") or info["url"]
        data = requests.get(url, headers=UA, timeout=120).content
        with Image.open(io.BytesIO(data)) as im:
            im = im.convert("RGB")
            im.thumbnail((width, width))
            im.save(dst, quality=92)
        n += 1
        time.sleep(1.0)
    return n


def available_photos(raw_photos: Path) -> list[dict]:
    import yaml

    index = yaml.safe_load((ART_DIR / "index.yaml").read_text(encoding="utf-8"))
    avoid = {ph["file"]: tuple(tuple(r) for r in ph.get("avoid", [])) for ph in index.get("photos", [])}
    out = []
    for row in photo_list(ART_DIR):
        p = _local(raw_photos, row)
        if p.exists():
            out.append({"path": str(p), "licence": row["licence"], "attribution": row["attribution"],
                        "avoid": avoid.get(row["file"], ())})
    return out
