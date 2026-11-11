import csv
import json
import random
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from wl.catalog import class_index, load_catalog
from wl.dedupe import dedupe_samples, phash_groups
from wl.intake import Sample, build_dataset, check_licence, intake, remap
from wl.manifest import write_manifest

ROOT = Path(__file__).resolve().parents[1]
CATALOG = load_catalog(ROOT / "classes.yaml")


def make_image(path: Path, seed: int, size=(160, 120)) -> Path:
    """A synthetic picture: random blocks, so different seeds are far apart."""
    rng = random.Random(seed)
    img = Image.new("RGB", size, (rng.randrange(256),) * 3)
    d = ImageDraw.Draw(img)
    for _ in range(14):
        x, y = rng.randrange(size[0] - 20), rng.randrange(size[1] - 20)
        d.rectangle([x, y, x + rng.randrange(8, 60), y + rng.randrange(8, 60)],
                    fill=tuple(rng.randrange(256) for _ in range(3)))
    img.save(path, quality=95)
    return path


def sample(path, source="a", boxes=((0, 0.1, 0.1, 0.2, 0.2),)):
    return Sample(image_path=str(path), boxes=list(boxes), source=source, licence="CC BY 4.0", attribution=f"{source} by x")


def test_remap_known_aliases():
    assert remap("Check Engine", CATALOG) == "check_engine"
    assert remap("SRS-Airbag", CATALOG) == "airbag"
    assert remap("Anti Lock Braking System", CATALOG) == "abs"
    assert remap("  check_engine ", CATALOG) == "check_engine"


def test_remap_unknown_returns_none():
    assert remap("Slippery road", CATALOG) is None
    assert remap("", CATALOG) is None
    assert remap("0", CATALOG) is None
    # the circled (!) "hand brake" icon is the brake-system symbol in the other sources: ambiguous, never guessed
    assert remap("HandBrakeWarning", CATALOG) is None


def test_unknown_class_box_dropped_not_relabelled(tmp_path):
    raw = tmp_path / "raw" / "src"
    (raw / "train").mkdir(parents=True)
    make_image(raw / "train" / "a.jpg", 1)
    make_image(raw / "train" / "b.jpg", 2)
    coco = {
        "images": [{"id": 1, "file_name": "a.jpg", "width": 160, "height": 120},
                   {"id": 2, "file_name": "b.jpg", "width": 160, "height": 120}],
        "categories": [{"id": 1, "name": "Check Engine"}, {"id": 2, "name": "Slippery road"}],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [16, 12, 32, 24]},
            {"id": 2, "image_id": 1, "category_id": 2, "bbox": [80, 60, 32, 24]},
            {"id": 3, "image_id": 2, "category_id": 2, "bbox": [10, 10, 20, 20]},
        ],
    }
    (raw / "train" / "_annotations.coco.json").write_text(json.dumps(coco))
    source = {"name": "src", "slug": "src", "licence": "CC BY 4.0", "attribution": "x", "role": "train"}
    stats = {}
    samples = intake(source, CATALOG, tmp_path / "raw", stats=stats)
    # b.jpg only had an unsupported symbol: no sample. a.jpg keeps one box.
    assert [Path(s.image_path).name for s in samples] == ["a.jpg"]
    (cls, x, y, w, h), = samples[0].boxes
    assert cls == class_index(CATALOG)["check_engine"]
    assert (x, y, w, h) == pytest.approx((0.1, 0.1, 0.2, 0.2))
    assert stats["boxes_kept"] == 1 and stats["boxes_dropped"] == 2
    assert stats["unmapped"] == {"Slippery road": 2}


def test_drop_partial_skips_images_that_lost_a_box(tmp_path):
    raw = tmp_path / "raw" / "src"
    raw.mkdir(parents=True)
    make_image(raw / "a.jpg", 1)
    coco = {"images": [{"id": 1, "file_name": "a.jpg", "width": 160, "height": 120}],
            "categories": [{"id": 1, "name": "Check Engine"}, {"id": 2, "name": "Slippery road"}],
            "annotations": [{"id": 1, "image_id": 1, "category_id": 1, "bbox": [16, 12, 32, 24]},
                            {"id": 2, "image_id": 1, "category_id": 2, "bbox": [80, 60, 32, 24]}]}
    (raw / "_annotations.coco.json").write_text(json.dumps(coco))
    source = {"name": "src", "slug": "src", "licence": "CC BY 4.0", "attribution": "x", "role": "test"}
    assert intake(source, CATALOG, tmp_path / "raw", drop_partial=True) == []
    assert len(intake(source, CATALOG, tmp_path / "raw")) == 1


def test_phash_groups_near_duplicates(tmp_path):
    a = make_image(tmp_path / "a.png", 1)
    Image.open(a).save(tmp_path / "a90.jpg", quality=90)
    b = make_image(tmp_path / "b.png", 2)
    groups = phash_groups([str(a), str(tmp_path / "a90.jpg"), str(b)])
    sets = sorted(sorted(Path(p).name for p in g) for g in groups)
    assert sets == [["a.png", "a90.jpg"], ["b.png"]]


def test_test_split_wins_dedupe(tmp_path):
    img = make_image(tmp_path / "t.png", 5)
    Image.open(img).save(tmp_path / "t_copy.jpg", quality=90)
    other = make_image(tmp_path / "o.png", 9)
    train = [sample(tmp_path / "t_copy.jpg", "tr"), sample(other, "tr")]
    test = [sample(img, "te")]
    kept_train, removed, groups = dedupe_samples(train, test)
    assert [Path(s.image_path).name for s in kept_train] == ["o.png"]
    assert len(removed) == 1
    assert len(groups) >= 2


def test_manifest_has_licence_and_attribution_for_every_row(tmp_path):
    imgs = [make_image(tmp_path / f"{i}.png", i) for i in range(3)]
    samples = [sample(p, boxes=((i, 0.1, 0.1, 0.1, 0.1),)) for i, p in enumerate(imgs)]
    out = tmp_path / "manifest.csv"
    write_manifest(samples, "train", out)
    rows = list(csv.DictReader(out.open()))
    assert [r["image"] for r in rows] == [str(p) for p in imgs]
    for r in rows:
        assert r["licence"] and r["attribution"] and r["split"] == "train" and r["source"]
    assert rows[1]["classes"] == "1"
    bad = [Sample(str(imgs[0]), [], "a", "", "x")]
    with pytest.raises(ValueError):
        write_manifest(bad, "train", tmp_path / "bad.csv")


@pytest.mark.parametrize("lic", ["CC BY-NC", "CC BY-ND", "CC BY-NC-SA 4.0", "Public Domain Mark?", "", "MIT"])
def test_rejects_nc_nd_licences(lic):
    with pytest.raises(ValueError):
        check_licence(lic)


@pytest.mark.parametrize("lic", ["CC BY 4.0", "CC BY-SA 4.0", "CC0 1.0", "Public Domain"])
def test_accepts_open_licences(lic):
    assert check_licence(lic) == lic


def test_build_dataset_val_is_group_split_and_layout(tmp_path):
    tr = []
    for i in range(20):
        p = make_image(tmp_path / f"s{i}.png", 100 + i)
        tr.append(sample(p, "tr", boxes=((3, 0.2, 0.2, 0.3, 0.3),)))
    te = [sample(make_image(tmp_path / "t.png", 7), "te")]
    out = tmp_path / "data" / "v1"
    info = build_dataset(tr, te, out, CATALOG, seed=1110)
    assert info["val"] == 2 and info["train"] == 18 and info["test"] == 1
    for split in ("train", "val", "test"):
        coco = json.loads((out / "labels" / split / "annotations.json").read_text())
        assert len(coco["categories"]) == 40 and coco["categories"][0]["id"] == 0
        assert len(coco["images"]) == info[split]
        for im in coco["images"]:
            assert (out / "images" / split / im["file_name"]).exists()
    rows = list(csv.DictReader((out / "manifest.csv").open()))
    assert len(rows) == 21 and {r["split"] for r in rows} == {"train", "val", "test"}
    # same seed, same split
    info2 = build_dataset(tr, te, tmp_path / "data" / "v1b", CATALOG, seed=1110)
    assert info2 == info


# ---- fix round 1: Roboflow augmented copies and mirrored variants ----

from PIL import ImageOps  # noqa: E402

from wl.mirror import TemplateBank, choose_variant, select_variants, stem_of  # noqa: E402


def test_stem_of_strips_roboflow_suffix():
    assert stem_of("/x/train/0-1-870x580_png_jpg.rf.26f10b256551e76944f74c66999b22e7.jpg") == "0-1-870x580_png_jpg"
    assert stem_of("plain.png") == "plain"


def test_intake_sets_group_key_from_rf_stem(tmp_path):
    raw = tmp_path / "raw" / "src" / "train"
    raw.mkdir(parents=True)
    names = ["pic_jpg.rf.aaa111.jpg", "pic_jpg.rf.bbb222.jpg", "other_jpg.rf.ccc333.jpg"]
    for i, n in enumerate(names):
        make_image(raw / n, i)
    coco = {"images": [{"id": i, "file_name": n, "width": 160, "height": 120} for i, n in enumerate(names)],
            "categories": [{"id": 1, "name": "Check Engine"}],
            "annotations": [{"id": i, "image_id": i, "category_id": 1, "bbox": [16, 12, 32, 24]} for i in range(3)]}
    (raw / "_annotations.coco.json").write_text(json.dumps(coco))
    source = {"name": "src", "slug": "src", "licence": "CC BY 4.0", "attribution": "x", "role": "train"}
    s = intake(source, CATALOG, tmp_path / "raw")
    assert [x.group_key for x in s] == ["src:pic_jpg", "src:pic_jpg", "src:other_jpg"]


def test_phash_groups_uses_keys_for_dissimilar_copies(tmp_path):
    a, b = make_image(tmp_path / "a.png", 1), make_image(tmp_path / "b.png", 2)
    assert len(phash_groups([str(a), str(b)])) == 2
    assert len(phash_groups([str(a), str(b)], keys=["k", "k"])) == 1


def test_test_stem_wins_even_when_augmented_copy_differs_visually(tmp_path):
    t = make_image(tmp_path / "t_jpg.rf.t1.jpg", 5)
    aug = make_image(tmp_path / "t_jpg.rf.t2.jpg", 77)  # sheared/flipped copy: far in phash
    other = make_image(tmp_path / "o.png", 9)
    train = [sample(aug, "tr"), sample(other, "tr")]
    train[0].group_key = "te:t_jpg"
    test = [sample(t, "te")]
    test[0].group_key = "te:t_jpg"
    kept, removed, _ = dedupe_samples(train, test)
    assert [Path(s.image_path).name for s in kept] == ["o.png"] and len(removed) == 1


def test_val_never_splits_an_augmented_group(tmp_path):
    tr = []
    for i in range(10):  # 10 originals x 3 visually different copies; `source` names the original
        for j in range(3):
            s = sample(make_image(tmp_path / f"o{i}_jpg.rf.{j}.jpg", 1000 + i * 10 + j), f"orig{i}")
            s.group_key = f"tr:o{i}_jpg"
            tr.append(s)
    te = [sample(make_image(tmp_path / "t.png", 7), "te")]
    out = tmp_path / "d"
    info = build_dataset(tr, te, out, CATALOG, seed=1110)
    assert info["val"] == 3 and info["train"] == 27
    splits = {}
    for r in csv.DictReader((out / "manifest.csv").open()):
        splits.setdefault(r["source"], set()).add(r["split"])
    assert all(len(v) == 1 for v in splits.values())


def _glyph(seed: int, mirrored: bool, size=(120, 120)) -> Image.Image:
    """Asymmetric glyph (an F with a hook) on a dark ground, slight jitter by seed."""
    rng = random.Random(seed)
    im = Image.new("RGB", size, (10, 10, 10))
    d = ImageDraw.Draw(im)
    j = lambda: rng.randrange(-2, 3)  # noqa: E731
    d.rectangle([30 + j(), 20, 42 + j(), 100], fill=(240, 200, 0))
    d.rectangle([30, 20 + j(), 90 + j(), 32], fill=(240, 200, 0))
    d.rectangle([30, 54, 70 + j(), 64 + j()], fill=(240, 200, 0))
    d.rectangle([80 + j(), 20, 90, 44], fill=(240, 200, 0))
    return ImageOps.mirror(im) if mirrored else im


def _glyph_sample(tmp_path, name, seed, mirrored, cid):
    p = tmp_path / name
    _glyph(seed, mirrored).save(p, quality=95)
    s = sample(p, "g", boxes=((cid, 0.1, 0.1, 0.8, 0.8),))
    s.group_key = "g:stem"
    return s


def test_mirror_rule_keeps_upright_variant_of_non_flip_safe_class(tmp_path):
    cid = class_index(CATALOG)["check_engine"]  # flip_safe False
    safe = {class_index(CATALOG)["master_warning"]}
    templates = [_glyph_sample(tmp_path, f"t{i}.png", i, False, cid) for i in range(8)]
    bank = TemplateBank.from_samples(templates, {cid}, per_class=8)
    up = _glyph_sample(tmp_path, "up.png", 50, False, cid)
    mir = _glyph_sample(tmp_path, "mir.png", 51, True, cid)
    assert choose_variant([mir, up], bank, safe, 0.05) is up
    assert choose_variant([mir], bank, safe, 0.05) is None          # mirrored non-flip-safe: dropped
    kept, st = select_variants([mir, up], bank, safe, 0.05)
    assert kept == [up] and st["dropped_originals"] == 0


def test_mirror_rule_allows_either_orientation_for_flip_safe_only_boxes(tmp_path):
    cid = class_index(CATALOG)["check_engine"]
    safe_cid = class_index(CATALOG)["master_warning"]
    bank = TemplateBank.from_samples([_glyph_sample(tmp_path, f"t{i}.png", i, False, cid) for i in range(8)], {cid}, per_class=8)
    mir = _glyph_sample(tmp_path, "m.png", 60, True, safe_cid)
    assert choose_variant([mir], bank, {safe_cid}, 0.05) is mir


def test_mirror_rule_drops_undecidable_when_class_has_no_templates(tmp_path):
    cid = class_index(CATALOG)["check_engine"]
    other = class_index(CATALOG)["low_beam"]
    bank = TemplateBank.from_samples([_glyph_sample(tmp_path, f"t{i}.png", i, False, cid) for i in range(8)], {cid}, per_class=8)
    v = _glyph_sample(tmp_path, "v.png", 61, False, other)
    assert choose_variant([v], bank, set(), 0.05) is None
