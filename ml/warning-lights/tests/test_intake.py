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
