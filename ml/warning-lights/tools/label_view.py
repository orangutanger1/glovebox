"""Labelling aids for the test set (the builder labels by eye; these only render pictures).

    .venv/bin/python -I tools/label_view.py grid IMG OUT [x0 y0 x1 y1] [--step N] [--width W]
        crop (image pixel coords), upscale to W px wide, draw a coordinate grid every N image px
    .venv/bin/python -I tools/label_view.py check LABEL.json IMG OUT [x0 y0 x1 y1] [--width W]
        draw the labelled boxes (class, colour) and ignore regions (dashed grey) back on the image
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from PIL import Image, ImageDraw  # noqa: E402

from wl.label import load_labels  # noqa: E402

INK = {"red": (255, 40, 40), "amber": (255, 170, 0), "green": (0, 230, 0), "blue": (60, 140, 255), "white": (255, 255, 255)}


def _args(argv):
    opts = {"--step": None, "--width": "1400"}
    pos = []
    it = iter(argv)
    for a in it:
        if a in opts:
            opts[a] = next(it)
        else:
            pos.append(a)
    return pos, opts


def _crop(im, region, width):
    x0, y0, x1, y1 = region or (0, 0, im.width, im.height)
    c = im.crop((x0, y0, x1, y1))
    s = width / c.width
    return c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS), (x0, y0, s)


def grid(img, out, region=None, step=None, width=1400):
    im = Image.open(img).convert("RGB")
    c, (x0, y0, s) = _crop(im, region, width)
    w = (region[2] - region[0]) if region else im.width
    step = step or max(5, int(round(w / 12 / 5)) * 5)
    d = ImageDraw.Draw(c)
    gx = (x0 // step + 1) * step
    while (gx - x0) * s < c.width:
        X = (gx - x0) * s
        d.line([(X, 0), (X, c.height)], fill=(0, 255, 255), width=1)
        d.text((X + 2, 2), str(int(gx)), fill=(0, 255, 255))
        gx += step
    gy = (y0 // step + 1) * step
    while (gy - y0) * s < c.height:
        Y = (gy - y0) * s
        d.line([(0, Y), (c.width, Y)], fill=(255, 0, 255), width=1)
        d.text((2, Y + 2), str(int(gy)), fill=(255, 0, 255))
        gy += step
    c.save(out, quality=92)


def check(label, img, out, region=None, width=1400):
    lbl = load_labels(label)
    im = Image.open(img).convert("RGB")
    assert im.size == (lbl.width, lbl.height), (im.size, lbl.width, lbl.height)
    c, (x0, y0, s) = _crop(im, region, width)
    d = ImageDraw.Draw(c)
    for i, b in enumerate(lbl.boxes):
        r = [(b.x0 - x0) * s, (b.y0 - y0) * s, (b.x1 - x0) * s, (b.y1 - y0) * s]
        d.rectangle(r, outline=(0, 255, 255), width=1)
        d.text((r[0], r[3] + 1), f"{i}:{b.cls}", fill=INK.get(b.colour, (255, 0, 255)))
    for g in lbl.ignore:
        r = [(g.x0 - x0) * s, (g.y0 - y0) * s, (g.x1 - x0) * s, (g.y1 - y0) * s]
        for k in range(int(r[0]), int(r[2]), 6):
            d.line([(k, r[1]), (min(k + 3, r[2]), r[1])], fill=(200, 200, 200))
            d.line([(k, r[3]), (min(k + 3, r[2]), r[3])], fill=(200, 200, 200))
        d.text((r[0], r[1] - 11), "ign", fill=(200, 200, 200))
    c.save(out, quality=92)


if __name__ == "__main__":
    pos, o = _args(sys.argv[1:])
    if pos[0] == "grid":
        reg = tuple(int(float(v)) for v in pos[3:7]) if len(pos) >= 7 else None
        grid(pos[1], pos[2], reg, int(o["--step"]) if o["--step"] else None, int(o["--width"]))
    elif pos[0] == "check":
        reg = tuple(int(float(v)) for v in pos[4:8]) if len(pos) >= 8 else None
        check(pos[1], pos[2], pos[3], reg, int(o["--width"]))
