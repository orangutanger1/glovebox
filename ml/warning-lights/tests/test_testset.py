"""Held-out real test set: harvest licence filter, labels, stats, manifest, train/test leak."""

import csv
import json
import random
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from wl.catalog import load_catalog
from wl.harvest import Candidate, harvest, normalise_licence
from wl.label import Box, Ignore, ImageLabels, is_red, load_labels, save_labels
from wl import testset as ts  # module import: pytest would collect a bare `testset_stats` as a test
from wl.testset import MANIFEST_FIELDS, find_leaks, read_manifest, remove_from_dataset, write_manifest

ROOT = Path(__file__).resolve().parents[1]
CATALOG = load_catalog(ROOT / "classes.yaml")
TESTSET = ROOT / "testset"


def make_image(path: Path, seed: int, size=(160, 120)) -> Path:
    rng = random.Random(seed)
    img = Image.new("RGB", size, (rng.randrange(256),) * 3)
    d = ImageDraw.Draw(img)
    for _ in range(14):
        x, y = rng.randrange(size[0] - 20), rng.randrange(size[1] - 20)
        d.rectangle([x, y, x + rng.randrange(8, 60), y + rng.randrange(8, 60)],
                    fill=tuple(rng.randrange(256) for _ in range(3)))
    img.save(path, quality=95)
    return path


# ---- harvest ------------------------------------------------------------------------------------

def _commons_page(title, short, artist="<a href='x'>Some One</a>"):
    return {"title": f"File:{title}", "imageinfo": [{
        "url": f"https://upload.wikimedia.org/{title}", "thumburl": f"https://upload.wikimedia.org/thumb/{title}",
        "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{title}", "width": 2000, "height": 1500,
        "extmetadata": {"LicenseShortName": {"value": short}, "Artist": {"value": artist}}}]}


def test_harvest_filters_licence():
    pages = [_commons_page("Ok BY.jpg", "CC BY 4.0"), _commons_page("Ok SA.jpg", "CC BY-SA 3.0"),
             _commons_page("Ok zero.jpg", "CC0"), _commons_page("Ok pd.jpg", "Public domain"),
             _commons_page("Bad NC.jpg", "CC BY-NC 2.0"), _commons_page("Bad ND.jpg", "CC BY-ND 4.0"),
             _commons_page("Bad NCSA.jpg", "CC BY-NC-SA 2.0"), _commons_page("Bad GFDL.jpg", "GFDL"),
             _commons_page("Bad none.jpg", "")]
    resp = {"query": {"pages": {str(i): p for i, p in enumerate(pages)}}}
    got = harvest("instrument cluster", source="commons", fetch=lambda url, params: resp)
    titles = sorted(c.title for c in got)
    assert titles == ["Ok BY.jpg", "Ok SA.jpg", "Ok pd.jpg", "Ok zero.jpg"]
    by = {c.title: c for c in got}
    assert by["Ok BY.jpg"].licence == "CC BY 4.0"
    assert by["Ok BY.jpg"].author == "Some One"  # HTML stripped
    assert by["Ok BY.jpg"].url.startswith("https://upload.wikimedia.org/")
    # narrower licence set: only CC0 / public domain
    got = harvest("x", licences=("cc0",), source="commons", fetch=lambda url, params: resp)
    assert sorted(c.title for c in got) == ["Ok pd.jpg", "Ok zero.jpg"]

    ov = {"results": [
        {"id": "1", "title": "a", "url": "https://live.staticflickr.com/1.jpg", "creator": "A",
         "license": "by", "license_version": "2.0", "foreign_landing_url": "https://flickr.com/p/1", "source": "flickr"},
        {"id": "2", "title": "b", "url": "https://live.staticflickr.com/2.jpg", "creator": "B",
         "license": "by-nc", "license_version": "2.0", "foreign_landing_url": "https://flickr.com/p/2", "source": "flickr"},
        {"id": "3", "title": "c", "url": "https://live.staticflickr.com/3.jpg", "creator": "C",
         "license": "by-nd", "license_version": "2.0", "foreign_landing_url": "https://flickr.com/p/3", "source": "flickr"},
        {"id": "4", "title": "d", "url": "https://live.staticflickr.com/4.jpg", "creator": "D",
         "license": "pdm", "license_version": "1.0", "foreign_landing_url": "https://flickr.com/p/4", "source": "flickr"},
    ]}
    got = harvest("dashboard", source="openverse", fetch=lambda url, params: ov)
    assert [(c.title, c.licence) for c in got] == [("a", "CC BY 2.0"), ("d", "Public Domain")]
    assert all(isinstance(c, Candidate) and c.page for c in got)


def test_normalise_licence_rejects_nc_nd():
    for bad in ("CC BY-NC 4.0", "CC BY-ND 2.0", "CC BY-NC-ND 3.0", "cc-by-nc-sa-2.0", "by-nc", "All rights reserved",
                "GFDL", "", None):
        assert normalise_licence(bad) is None, bad
    assert normalise_licence("CC BY-SA 2.5") == "CC BY-SA 2.5"
    assert normalise_licence("by-sa", "4.0") == "CC BY-SA 4.0"
    assert normalise_licence("cc0", "1.0") == "CC0"
    assert normalise_licence("Public domain") == "Public Domain"


# ---- labels and stats -----------------------------------------------------------------------------

def _write_fixture(root: Path):
    (root / "labels").mkdir(parents=True)
    a = ImageLabels(image="a.jpg", width=100, height=100, make="Toyota", boxes=[
        Box("oil_pressure", "red", 1, 1, 10, 10),         # stop -> red
        Box("brake_system", "red", 11, 1, 20, 10),        # colour_decides, red -> red
        Box("brake_system", "amber", 21, 1, 30, 10),      # colour_decides, amber -> not red
        Box("check_engine", "amber", 31, 1, 40, 10),      # soon -> not red
        Box("tpms", "amber", 41, 1, 50, 10),              # stop severity -> counts as red-level
        Box("seat_belt", "red", 51, 1, 60, 10),           # info, red glyph -> not stop-level
    ], ignore=[Ignore(70, 70, 80, 80, "unknown symbol")])
    b = ImageLabels(image="b.jpg", width=100, height=100, make="Ford", boxes=[
        Box("master_warning", "amber", 1, 1, 10, 10),     # colour_decides amber -> not red
        Box("power_steering", "red", 11, 1, 20, 10),      # red
        Box("charging", "red", 21, 1, 30, 10),            # red
    ])
    c = ImageLabels(image="c.jpg", width=100, height=100, make="Toyota", boxes=[])
    for lbl in (a, b, c):
        save_labels(lbl, root / "labels" / (Path(lbl.image).stem + ".json"))
    write_manifest([
        {"file": "a.jpg", "source": "commons", "url": "https://x/a.jpg", "page": "https://x/a", "author": "A",
         "licence": "CC BY 4.0", "title": "a", "make": "Toyota"},
        {"file": "b.jpg", "source": "openverse", "url": "https://x/b.jpg", "page": "https://x/b", "author": "B",
         "licence": "CC0", "title": "b", "make": "Ford"},
        {"file": "c.jpg", "source": "commons", "url": "https://x/c.jpg", "page": "https://x/c", "author": "C",
         "licence": "CC BY-SA 4.0", "title": "c", "make": "Toyota"},
    ], root / "manifest.csv")


def test_labelme_roundtrip(tmp_path):
    _write_fixture(tmp_path)
    lbl = load_labels(tmp_path / "labels" / "a.json")
    assert lbl.make == "Toyota" and len(lbl.boxes) == 6 and lbl.boxes[1] == Box("brake_system", "red", 11, 1, 20, 10)
    assert lbl.ignore == [Ignore(70, 70, 80, 80, "unknown symbol")]
    raw = json.loads((tmp_path / "labels" / "a.json").read_text())
    assert raw["shapes"][0]["shape_type"] == "rectangle" and raw["shapes"][0]["label"] == "oil_pressure"
    assert raw["imagePath"] == "a.jpg" and raw["imageData"] is None


def test_label_validation_rejects_bad_class_and_colour(tmp_path):
    with pytest.raises(ValueError):
        save_labels(ImageLabels("x.jpg", 10, 10, [Box("not_a_class", "red", 1, 1, 5, 5)]), tmp_path / "x.json",
                    catalog=CATALOG)
    with pytest.raises(ValueError):
        save_labels(ImageLabels("x.jpg", 10, 10, [Box("oil_pressure", "purple", 1, 1, 5, 5)]), tmp_path / "x.json",
                    catalog=CATALOG)
    with pytest.raises(ValueError):  # box outside the image
        save_labels(ImageLabels("x.jpg", 10, 10, [Box("oil_pressure", "red", 1, 1, 15, 5)]), tmp_path / "x.json",
                    catalog=CATALOG)


def test_is_red():
    assert is_red("oil_pressure", "red", CATALOG)
    assert is_red("brake_system", "red", CATALOG) and not is_red("brake_system", "amber", CATALOG)
    assert not is_red("check_engine", "amber", CATALOG)
    assert not is_red("seat_belt", "red", CATALOG)


def test_stats_counts_red(tmp_path):
    _write_fixture(tmp_path)
    st = ts.testset_stats(tmp_path)
    assert st["photos"] == 3
    assert st["makes"] == 2
    # oil_pressure, brake_system (red), tpms (stop severity), power_steering (red), charging
    assert st["red_instances"] == 5
    assert st["red_per_class"] == {"oil_pressure": 1, "brake_system": 1, "tpms": 1, "power_steering": 1,
                                   "charging": 1}
    assert st["observed_red"] == 5  # boxes whose lit colour is red, any class (incl. seat_belt)
    assert st["per_class"]["brake_system"] == 2
    assert st["per_class"]["oil_pressure"] == 1
    assert st["photos_with_red"] == 2
    assert st["ignore_regions"] == 1
    assert st["boxes"] == 9


# ---- manifest -----------------------------------------------------------------------------------

def test_manifest_rejects_missing_fields(tmp_path):
    row = {"file": "a.jpg", "source": "commons", "url": "https://x", "page": "p", "author": "", "licence": "CC0",
           "title": "a", "make": ""}
    with pytest.raises(ValueError):
        write_manifest([row], tmp_path / "m.csv")
    with pytest.raises(ValueError):
        write_manifest([{**row, "author": "A", "licence": "CC BY-NC 2.0"}], tmp_path / "m.csv")


def test_manifest_rows_have_url_author_licence():
    rows = read_manifest(TESTSET / "manifest.csv")
    assert rows, "testset/manifest.csv is empty"
    assert tuple(rows[0].keys()) == MANIFEST_FIELDS
    files = set()
    for r in rows:
        assert r["url"].startswith("https://"), r
        assert r["author"].strip(), r
        assert r["title"].strip(), r
        assert normalise_licence(r["licence"]) is not None, r
        assert r["file"] not in files, f"duplicate {r['file']}"
        files.add(r["file"])
    labels = {p.stem for p in (TESTSET / "labels").glob("*.json")}
    assert labels == {Path(f).stem for f in files}, "every manifest row needs a label file and vice versa"
    for p in (TESTSET / "labels").glob("*.json"):
        lbl = load_labels(p)
        lbl.validate(CATALOG)


# ---- train/test leak ----------------------------------------------------------------------------

def test_find_leaks_and_removal(tmp_path):
    imgs = tmp_path / "images"
    for sp in ("train", "val", "test"):
        (imgs / sp).mkdir(parents=True)
    t = make_image(imgs / "test" / "t.jpg", 1)
    Image.open(t).resize((150, 112)).save(imgs / "train" / "dup.jpg", quality=90)   # near-duplicate
    make_image(imgs / "train" / "ok.jpg", 2)
    make_image(imgs / "val" / "ok2.jpg", 3)
    leaks = find_leaks([str(t)], [str(p) for p in sorted((imgs / "train").glob("*")) + sorted((imgs / "val").glob("*"))])
    assert [Path(b).name for _, b, _ in leaks] == ["dup.jpg"]
    # a COCO dataset with the dup: removal rewrites annotations + manifest
    for sp, names in (("train", ["dup.jpg", "ok.jpg"]), ("val", ["ok2.jpg"])):
        (tmp_path / "labels" / sp).mkdir(parents=True)
        coco = {"images": [{"id": i + 1, "file_name": n, "width": 160, "height": 120} for i, n in enumerate(names)],
                "annotations": [{"id": i + 1, "image_id": i + 1, "category_id": 0, "bbox": [1, 1, 5, 5], "area": 25,
                                 "iscrowd": 0} for i in range(len(names))],
                "categories": [{"id": 0, "name": "oil_pressure"}]}
        (tmp_path / "labels" / sp / "annotations.json").write_text(json.dumps(coco))
    with (tmp_path / "manifest.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["image", "source", "licence", "attribution", "split", "classes"])
        w.writerow(["images/train/dup.jpg", "s", "CC BY 4.0", "a", "train", "0"])
        w.writerow(["images/train/ok.jpg", "s", "CC BY 4.0", "a", "train", "0"])
        w.writerow(["images/val/ok2.jpg", "s", "CC BY 4.0", "a", "val", "0"])
    n = remove_from_dataset(tmp_path, {"train": ["dup.jpg"]})
    assert n == 1
    coco = json.loads((tmp_path / "labels" / "train" / "annotations.json").read_text())
    assert [im["file_name"] for im in coco["images"]] == ["ok.jpg"] and len(coco["annotations"]) == 1
    assert not (imgs / "train" / "dup.jpg").exists()
    assert "dup.jpg" not in (tmp_path / "manifest.csv").read_text()


V1 = ROOT / "data" / "v1"


@pytest.mark.skipif(not (V1 / "labels" / "test" / "annotations.json").exists(), reason="data/v1 not built")
def test_no_train_test_phash_leak():
    """Every image in data/v1 test is > 6 phash bits from every train and val image (and v1-aug if built)."""
    from wl.testset import split_paths

    test = split_paths(V1, "test")
    others = split_paths(V1, "train") + split_paths(V1, "val")
    aug = ROOT / "data" / "v1-aug"
    if (aug / "labels" / "train" / "annotations.json").exists():
        others += split_paths(aug, "train")
    assert test and others
    leaks = find_leaks(test, others, cache=ROOT / "runs" / "testset" / "phash_cache.json")
    assert leaks == [], f"{len(leaks)} test images have a near-duplicate in train/val: {leaks[:5]}"


def test_find_repeats_flags_same_photo_twice(tmp_path):
    """The same photo reached via two sources (Commons + an Openverse Flickr mirror) is one test photo."""
    from wl.testset import find_repeats

    a = make_image(tmp_path / "a.jpg", 1)
    Image.open(a).resize((150, 112)).save(tmp_path / "a_mirror.jpg", quality=90)
    make_image(tmp_path / "b.jpg", 2)
    reps = find_repeats([str(p) for p in sorted(tmp_path.glob("*.jpg"))])
    assert [(Path(x).name, Path(y).name) for x, y, _ in reps] == [("a.jpg", "a_mirror.jpg")]


@pytest.mark.skipif(not (V1 / "labels" / "test" / "annotations.json").exists(), reason="data/v1 not built")
def test_no_repeated_photo_in_testset():
    from wl.testset import find_repeats, split_paths

    reps = find_repeats(split_paths(V1, "test"), cache=ROOT / "runs" / "testset" / "phash_cache.json")
    assert reps == [], f"same photo twice in the test set: {reps}"
