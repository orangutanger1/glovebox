"""Copy chosen Commons SVGs from raw/art/svg/ (untrusted downloads) into art/commons/
after sanitising and checking them, and write art/ART_LICENCES.csv.

    .venv/bin/python -I tools/import_art.py

raw/art/svg/meta.json is the Commons API metadata saved next to the downloads
(licence, author, page URL). Only CC0 / public domain / CC BY / CC BY-SA are taken.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from wl.symbols import ART_DIR, all_art_files, check_svg, sanitise_svg  # noqa: E402

RAW = HERE / "raw" / "art" / "svg"
OK = {"Public domain": "Public domain", "CC0": "CC0", "CC BY-SA 3.0": "CC BY-SA 3.0",
      "CC BY-SA 4.0": "CC BY-SA 4.0", "CC BY 4.0": "CC BY 4.0"}


def clean_name(title: str) -> str:
    stem = title[:-4] if title.lower().endswith(".svg") else title
    return re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_") + ".svg"


def main() -> None:
    meta = json.loads((RAW / "meta.json").read_text(encoding="utf-8"))
    by_dest = {"commons/" + clean_name(t): (t, m) for t, m in meta.items()}
    rows = []
    for f in all_art_files():
        if f.startswith("own/"):
            check_svg((ART_DIR / f).read_bytes())
            rows.append({"file": f, "source_url": "tools/make_own_art.py", "author": "Wrenchy (own work)",
                         "licence": "own work (CC0)", "attribution": "Own drawing, ISO 2575 style; CC0"})
            continue
        title, m = by_dest[f]
        lic = OK.get(m["licence"])
        if lic is None:
            raise SystemExit(f"{title}: licence {m['licence']!r} not accepted")
        data = sanitise_svg((RAW / m["local"]).read_bytes())
        (ART_DIR / f).write_bytes(data)
        author = re.sub(r"\s+", " ", m["artist"]).strip()
        author = re.sub(r"^Vectorization:\s*(.+)$", r"\1 (vectorization)", author)
        rows.append({"file": f, "source_url": m["page"], "author": author, "licence": lic,
                     "attribution": f'"{title}" by {author}, {lic}, via Wikimedia Commons'})
    import urllib.parse

    import yaml

    for ph in yaml.safe_load((ART_DIR / "index.yaml").read_text(encoding="utf-8")).get("photos", []):
        title = urllib.parse.unquote(ph["source_url"].rsplit("/wiki/File:", 1)[1]).replace("_", " ")
        rows.append({"file": ph["file"], "source_url": ph["source_url"], "author": ph["author"],
                     "licence": OK[ph["licence"]],
                     "attribution": f'"{title}" by {ph["author"]}, {ph["licence"]}, via Wikimedia Commons'})
    with (ART_DIR / "ART_LICENCES.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "source_url", "author", "licence", "attribution"])
        w.writeheader()
        w.writerows(rows)
    print(f"art: {sum(1 for r in rows if r['file'].startswith('commons/'))} Commons + "
          f"{sum(1 for r in rows if r['file'].startswith('own/'))} own SVGs")


if __name__ == "__main__":
    main()
