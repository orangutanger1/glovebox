"""manifest.csv: one row per image with its licence and attribution."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Mapping

FIELDS = ("image", "source", "licence", "attribution", "split", "classes")


def write_manifest(samples, split: str | Mapping[str, str], path, append: bool = False, rel_to=None) -> None:
    """`split` is one split name for all samples, or a map image_path -> split.
    Raises ValueError if any row would lack a licence or attribution."""
    rows = []
    for s in samples:
        if not s.licence or not s.attribution or not s.source:
            raise ValueError(f"{s.image_path}: licence, attribution and source are required in the manifest")
        sp = split if isinstance(split, str) else split[s.image_path]
        image = s.image_path
        if rel_to is not None and s.image_path in rel_to:
            image = rel_to[s.image_path]
        classes = ";".join(str(c) for c in sorted({b[0] for b in s.boxes}))
        rows.append({"image": image, "source": s.source, "licence": s.licence,
                     "attribution": s.attribution, "split": sp, "classes": classes})
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not (append and path.exists())
    with path.open("a" if append else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
