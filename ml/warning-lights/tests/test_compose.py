"""Synthetic compositor: every rule of spec section "2. Synthetic composites" pinned."""

from __future__ import annotations

import colorsys
import csv
import hashlib
import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from wl.catalog import load_catalog

HERE = Path(__file__).resolve().parents[1]
CATALOG = load_catalog(HERE / "classes.yaml")
HUES = {"red": 2.0, "amber": 36.0, "green": 130.0, "blue": 215.0}


def _rng(seed):
    return np.random.default_rng(seed)


def _dominant(img: Image.Image, box) -> tuple[str, float | None]:
    """Dominant lit colour inside a normalised box: ('white', None) or ('hue', degrees)."""
    W, H = img.size
    _, x, y, w, h = box
    crop = np.asarray(img.crop((int(x * W), int(y * H), int(np.ceil((x + w) * W)), int(np.ceil((y + h) * H))))
                      .convert("RGB"), dtype=np.float32) / 255.0
    px = crop.reshape(-1, 3)
    v = px.max(1)
    s = np.where(v > 0, (v - px.min(1)) / np.maximum(v, 1e-6), 0)
    bright = v > 0.45
    sat = bright & (s > 0.45)
    if sat.sum() < 0.25 * max(1, bright.sum()):
        return "white", None
    hues = np.array([colorsys.rgb_to_hsv(*p)[0] * 360 for p in px[sat]])
    hist, edges = np.histogram(hues, bins=72, range=(0, 360))
    k = int(hist.argmax())
    sel = hues[(hues >= edges[k] - 5) & (hues <= edges[k + 1] + 5)]
    return "hue", float(np.median(sel))


def _hue_ok(h: float, allowed) -> bool:
    for c in allowed:
        if c == "white":
            continue
        d = abs((h - HUES[c] + 180) % 360 - 180)
        if d <= 10:
            return True
    return False


# ---------- symbols ----------

def test_every_class_has_2_to_4_variants():
    from wl.symbols import variants

    for s in CATALOG:
        n = len(variants(s.id))
        assert 2 <= n <= 4, f"{s.id}: {n} variants"


def test_render_symbol_is_tight_rgba():
    from wl.symbols import render_symbol

    im = render_symbol("check_engine", 0, 64)
    assert im.mode == "RGBA" and max(im.size) == 64
    a = np.asarray(im)[..., 3]
    assert a.max() > 200
    # tight: ink touches every border
    assert a[0].max() > 0 and a[-1].max() > 0 and a[:, 0].max() > 0 and a[:, -1].max() > 0


def test_art_licences_cover_every_art_file():
    from wl.symbols import ART_DIR, all_art_files

    rows = list(csv.DictReader((ART_DIR / "ART_LICENCES.csv").open(encoding="utf-8")))
    listed = {r["file"] for r in rows}
    for f in all_art_files():
        assert f in listed, f"{f} missing from ART_LICENCES.csv"
    for r in rows:
        assert r["licence"] in {"CC0", "Public domain", "CC BY 4.0", "CC BY-SA 3.0", "CC BY-SA 4.0", "own work (CC0)"}, r
        assert r["author"] and r["source_url"]
        assert "NC" not in r["licence"] and "ND" not in r["licence"]


def test_committed_svgs_are_plain():
    from wl.symbols import ART_DIR, check_svg

    for p in sorted(ART_DIR.rglob("*.svg")):
        check_svg(p.read_bytes())  # raises on scripts, external refs, entities


@pytest.mark.parametrize("bad", [
    b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
    b'<image xlink:href="http://example.com/x.png"/></svg>',
    b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><rect onload="x()"/></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject/></svg>',
])
def test_check_svg_rejects_active_content(bad):
    from wl.symbols import check_svg

    with pytest.raises(ValueError):
        check_svg(bad)


# ---------- lit look ----------

def test_light_is_class_colour_glow_and_white_core():
    from wl.lit import light
    from wl.symbols import render_symbol

    m = render_symbol("oil_pressure", 0, 80)
    out = np.asarray(light(m, "amber", glow_radius=4.0, core_clip=0.9, hue_jitter=0.0), dtype=np.float32)
    a = out[..., 3] / 255
    src = np.zeros(a.shape, np.float32)
    s = np.asarray(m)[..., 3] / 255
    pad = (a.shape[0] - s.shape[0]) // 2, (a.shape[1] - s.shape[1]) // 2
    src[pad[0]:pad[0] + s.shape[0], pad[1]:pad[1] + s.shape[1]] = s
    assert (a[src < 0.01] > 0.02).any(), "glow must reach outside the shape"
    rgb = out[..., :3] / 255
    inner = rgb[src > 0.99]
    sat = (inner.max(1) - inner.min(1)) / np.maximum(inner.max(1), 1e-6)
    assert sat.min() < 0.4, "core is pushed toward white"
    edge = rgb[(src > 0.3) & (src < 0.7)]
    h = np.median([colorsys.rgb_to_hsv(*p)[0] * 360 for p in edge])
    assert abs(h - HUES["amber"]) < 10
    with pytest.raises(ValueError):
        light(m, "amber", glow_radius=4.0, core_clip=0.5)
    with pytest.raises(ValueError):
        light(m, "purple", glow_radius=4.0, core_clip=0.8)


def test_add_light_is_additive():
    from wl.lit import add_light, light
    from wl.symbols import render_symbol

    bg = np.full((120, 120, 3), 0.2, np.float32)
    before = bg.copy()
    add_light(bg, light(render_symbol("abs", 0, 60), "amber", 3.0, 0.8), 30, 30)
    assert (bg >= before - 1e-6).all() and bg.max() > 0.8


# ---------- compose ----------

@pytest.fixture(scope="module")
def batch():
    from wl.compose import compose

    rng = _rng(1110)
    return [compose(rng, CATALOG, int(rng.integers(1, 9))) for _ in range(200)]


def test_colour_only_from_class(batch):
    bad = []
    for smp in batch:
        for b in smp.boxes:
            sym = CATALOG[b[0]]
            kind, h = _dominant(smp.image, b)
            ok = ("white" in sym.colours) if kind == "white" else _hue_ok(h, sym.colours)
            if not ok:
                bad.append((sym.id, sym.colours, kind, h))
    n = sum(len(s.boxes) for s in batch)
    assert len(bad) <= 0.01 * n, f"{len(bad)}/{n} off-colour boxes, e.g. {bad[:5]}"


def test_box_count_1_to_8(batch):
    for smp in batch:
        assert 1 <= len(smp.boxes) <= 8


def test_box_width_2_to_12_percent(batch):
    for smp in batch:
        for _, x, y, w, h in smp.boxes:
            assert 0.02 <= w <= 0.12, w


def test_boxes_inside_frame(batch):
    for smp in batch:
        for _, x, y, w, h in smp.boxes:
            assert x >= 0 and y >= 0 and x + w <= 1 and y + h <= 1 and w > 0 and h > 0


def test_no_non_flip_safe_class_mirrored(batch):
    flip = {i for i, s in enumerate(CATALOG) if s.flip_safe}
    seen_mirrored = 0
    for smp in batch:
        for inst in smp.meta["lit"]:
            if inst["mirrored"]:
                seen_mirrored += 1
                assert inst["cls"] in flip, CATALOG[inst["cls"]].id
    assert seen_mirrored > 0  # flip-safe classes do get mirrored


def test_all_classes_appear(batch):
    seen = {b[0] for s in batch for b in s.boxes}
    assert seen == set(range(len(CATALOG)))


def test_ghosts_and_lookalikes_unlabelled():
    from wl.compose import compose

    rng = _rng(5)
    kinds = set()
    for _ in range(30):
        smp = compose(rng, CATALOG, 3, force_negatives=True)
        kinds |= {n["kind"] for n in smp.meta["negatives"]}
        assert len(smp.boxes) == len(smp.meta["lit"]) == 3
        lit_rects = sorted(tuple(round(v, 6) for v in i["box"]) for i in smp.meta["lit"])
        assert sorted(tuple(round(v, 6) for v in b[1:]) for b in smp.boxes) == lit_rects
        for n in smp.meta["negatives"]:
            if n["kind"] == "ghost":
                assert n["grey"], "ghosts are unlit grey"
            if n["kind"] in ("ghost", "reflection"):
                continue
            assert n.get("cls") is None, "a lit look-alike must not be a real class glyph"
    assert {"ghost", "gear", "menu", "reflection"} <= kinds


@pytest.mark.parametrize("cover,kept", [(0.0, True), (0.3, True), (0.4, True), (0.55, False), (0.8, False)])
def test_occluded_below_60_dropped(cover, kept):
    from wl.compose import compose

    smp = compose(_rng(11), CATALOG, 4, force_occlusion=cover)
    vis = [i["visible"] for i in smp.meta["lit"]]
    assert all(abs(v - (1 - cover)) < 0.03 for v in vis), vis
    assert len(smp.boxes) == (4 if kept else 0)


def test_seed_reproducible():
    from wl.compose import compose

    def once():
        smp = compose(_rng(42), CATALOG, 5)
        buf = io.BytesIO()
        smp.image.save(buf, "PNG")
        return hashlib.sha256(buf.getvalue()).hexdigest(), smp.boxes

    assert once() == once()


def test_generate_writes_train_only_dataset(tmp_path):
    import json

    from wl.compose import generate

    def run(out):
        return generate(out, 6, seed=3, catalog=CATALOG)

    run(tmp_path / "a")
    run(tmp_path / "b")
    fa = sorted((tmp_path / "a" / "images" / "train").iterdir())
    fb = sorted((tmp_path / "b" / "images" / "train").iterdir())
    assert len(fa) == 6 and [p.name for p in fa] == [p.name for p in fb]
    for p, q in zip(fa, fb):
        assert p.read_bytes() == q.read_bytes()
    coco = json.loads((tmp_path / "a" / "labels" / "train" / "annotations.json").read_text())
    assert len(coco["images"]) == 6 and len(coco["categories"]) == len(CATALOG)
    rows = list(csv.DictReader((tmp_path / "a" / "manifest.csv").open(encoding="utf-8")))
    assert len(rows) == 6
    for r in rows:
        assert r["split"] == "train" and r["source"] == "synthetic"
        assert r["licence"] in {"CC0", "CC BY 4.0", "CC BY-SA 4.0"}
        assert r["attribution"]
        assert (tmp_path / "a" / r["image"]).is_file()
