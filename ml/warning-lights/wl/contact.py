"""Label QA contact sheets: random boxes cropped with context, labelled by class."""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw

TILE = 150
LABEL_H = 22
COLS = 10
PER_PAGE = 50


def contact_sheet(samples, n: int, out, names: list[str] | None = None, seed: int = 0) -> list[Path]:
    """Write contact sheets of up to n random boxes. Returns the page files
    (`out` with _1, _2... before the suffix; 50 tiles per page so each is readable)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    boxes = [(s, b) for s in samples for b in s.boxes]
    random.Random(seed).shuffle(boxes)
    boxes = boxes[:n]
    pages: list[Path] = []
    for p0 in range(0, len(boxes), PER_PAGE):
        chunk = boxes[p0 : p0 + PER_PAGE]
        rows = (len(chunk) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * TILE, rows * (TILE + LABEL_H)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for i, (s, (cid, x, y, w, h)) in enumerate(chunk):
            with Image.open(s.image_path) as im:
                im = im.convert("RGB")
                W, H = im.size
                px, py, pw, ph = x * W, y * H, w * W, h * H
                m = 0.35 * max(pw, ph)
                crop = im.crop((int(px - m), int(py - m), int(px + pw + m), int(py + ph + m)))
                crop.thumbnail((TILE - 2, TILE - 2))
                tx, ty = (i % COLS) * TILE, (i // COLS) * (TILE + LABEL_H)
                sheet.paste(crop, (tx + 1, ty + 1))
                # box outline, scaled to the crop
                sc = crop.width / max(1.0, pw + 2 * m) if (pw + 2 * m) >= (ph + 2 * m) else crop.height / (ph + 2 * m)
                d.rectangle([tx + 1 + m * sc, ty + 1 + m * sc, tx + 1 + (m + pw) * sc, ty + 1 + (m + ph) * sc],
                            outline=(255, 0, 255))
            label = names[cid] if names else str(cid)
            d.text((tx + 3, ty + TILE + 4), f"{p0 + i + 1}. {label}"[:24], fill=(255, 255, 255))
        page = out.with_name(f"{out.stem}_{p0 // PER_PAGE + 1}{out.suffix or '.png'}")
        sheet.save(page)
        pages.append(page)
    return pages
