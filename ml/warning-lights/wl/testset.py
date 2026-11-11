"""The held-out real test set: manifest, stats, train/test leak check, and the data/v1 test split.

testset/ (committed):
  manifest.csv     one row per image: file, source, url, page, author, licence, title, make, raw
                   (raw = where the image lives under raw/: testset/<file> for harvested photos,
                   <slug>/<split>/<name> for the held-out Roboflow projects)
  labels/<stem>.json  labelme JSON per image (see wl/label.py: colour per box, ignore regions)
Images are not committed; harvested ones are re-fetched from `url` into raw/testset/.

The test split of data/v1 is written from testset/ only (`write_test_split`). Train/val images
within phash distance 6 of any test image are removed from data/v1 (test wins) and from
data/v1-aug (their augmented copies).
"""

from __future__ import annotations

import csv
import json
import os
import shutil
from pathlib import Path

from .harvest import normalise_licence
from .label import is_red, load_labels

MANIFEST_FIELDS = ("file", "source", "url", "page", "author", "licence", "title", "make", "raw")
_REQUIRED = ("file", "source", "url", "author", "licence", "title")


def write_manifest(rows: list[dict], path) -> None:
    for r in rows:
        missing = [k for k in _REQUIRED if not str(r.get(k, "")).strip()]
        if missing:
            raise ValueError(f"{r.get('file')}: manifest row lacks {missing}")
        if normalise_licence(r["licence"]) is None:
            raise ValueError(f"{r['file']}: licence {r['licence']!r} is not accepted")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in MANIFEST_FIELDS})


def read_manifest(path) -> list[dict]:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _catalog():
    from .catalog import load_catalog

    return load_catalog(Path(__file__).resolve().parents[1] / "classes.yaml")


def testset_stats(path, catalog=None) -> dict:
    """{photos, makes, red_instances, per_class, ...} over testset/labels/*.json (+ manifest makes)."""
    path = Path(path)
    catalog = catalog or _catalog()
    rows = {Path(r["file"]).stem: r for r in read_manifest(path / "manifest.csv")} \
        if (path / "manifest.csv").exists() else {}
    per_class: dict[str, int] = {}
    red_per_class: dict[str, int] = {}
    per_source: dict[str, dict] = {}
    makes: dict[str, int] = {}
    photos = boxes = red = observed_red = ignore = with_red = 0
    for p in sorted((path / "labels").glob("*.json")):
        lbl = load_labels(p)
        photos += 1
        row = rows.get(p.stem, {})
        make = lbl.make or row.get("make", "")
        if make:
            makes[make] = makes.get(make, 0) + 1
        src = row.get("source", "").split(":")[0] or "unknown"
        ps = per_source.setdefault(src, {"photos": 0, "boxes": 0, "red_instances": 0})
        ps["photos"] += 1
        n_red = 0
        for b in lbl.boxes:
            boxes += 1
            ps["boxes"] += 1
            per_class[b.cls] = per_class.get(b.cls, 0) + 1
            if b.colour == "red":
                observed_red += 1
            if is_red(b.cls, b.colour, catalog):
                n_red += 1
                red_per_class[b.cls] = red_per_class.get(b.cls, 0) + 1
        red += n_red
        ps["red_instances"] += n_red
        with_red += bool(n_red)
        ignore += len(lbl.ignore)
    order = {s.id: i for i, s in enumerate(catalog)}
    return {
        "photos": photos,
        "makes": len(makes),
        "red_instances": red,
        "per_class": dict(sorted(per_class.items(), key=lambda kv: order.get(kv[0], 99))),
        "red_per_class": dict(sorted(red_per_class.items(), key=lambda kv: order.get(kv[0], 99))),
        "observed_red": observed_red,
        "photos_with_red": with_red,
        "boxes": boxes,
        "ignore_regions": ignore,
        "per_source": per_source,
        "make_list": dict(sorted(makes.items(), key=lambda kv: (-kv[1], kv[0]))),
        "classes_missing": [s.id for s in catalog if s.id not in per_class],
    }


# ---- phash leak check ---------------------------------------------------------------------------

def _hashes(paths: list[str], cache=None) -> list[int]:
    from .dedupe import phash64

    store: dict = {}
    if cache is not None and Path(cache).exists():
        try:
            store = json.loads(Path(cache).read_text(encoding="utf-8"))
        except ValueError:
            store = {}
    out, dirty = [], False
    for p in paths:
        st = os.stat(p)
        key = f"{os.path.abspath(p)}|{st.st_size}|{int(st.st_mtime)}"
        h = store.get(key)
        if h is None:
            h = store[key] = str(phash64(p))
            dirty = True
        out.append(int(h))
    if cache is not None and dirty:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        Path(cache).write_text(json.dumps(store), encoding="utf-8")
    return out


def find_leaks(test: list[str], others: list[str], max_distance: int = 6, cache=None) -> list[tuple[str, str, int]]:
    """(test image, other image, distance) for every pair within max_distance phash bits."""
    import numpy as np

    from .dedupe import _POP16

    if not test or not others:
        return []
    th = np.array(_hashes(list(test), cache), dtype=np.uint64)
    oh = np.array(_hashes(list(others), cache), dtype=np.uint64)
    out = []
    for i, h in enumerate(th):
        dist = _POP16[(oh ^ h).view(np.uint16).reshape(-1, 4)].sum(axis=1)
        for j in np.nonzero(dist <= max_distance)[0]:
            out.append((test[i], others[int(j)], int(dist[j])))
    return out


def find_repeats(paths: list[str], max_distance: int = 2, cache=None) -> list[tuple[str, str, int]]:
    """(a, b, distance) for pairs within the test set that are the same photo, e.g. one Flickr upload found
    on Commons and again through Openverse. Tighter than the leak rule: the Roboflow icon-on-black frames
    sit 4 bits apart while showing different symbols."""
    import numpy as np

    from .dedupe import _POP16

    if len(paths) < 2:
        return []
    h = np.array(_hashes(list(paths), cache), dtype=np.uint64)
    out = []
    for i in range(len(paths) - 1):
        dist = _POP16[(h[i + 1:] ^ h[i]).view(np.uint16).reshape(-1, 4)].sum(axis=1)
        for j in np.nonzero(dist <= max_distance)[0]:
            out.append((paths[i], paths[i + 1 + int(j)], int(dist[j])))
    return out


def split_paths(dataset, split: str) -> list[str]:
    dataset = Path(dataset)
    coco = json.loads((dataset / "labels" / split / "annotations.json").read_text(encoding="utf-8"))
    return [str(dataset / "images" / split / im["file_name"]) for im in coco["images"]]


def remove_from_dataset(dataset, files: dict[str, list[str]]) -> int:
    """Remove images (by file_name, per split) from a COCO dataset dir: annotations.json, manifest.csv
    and the image file. Returns how many images were removed."""
    dataset = Path(dataset)
    n = 0
    gone_rel = set()
    for split, names in files.items():
        names = set(names)
        if not names:
            continue
        ap = dataset / "labels" / split / "annotations.json"
        coco = json.loads(ap.read_text(encoding="utf-8"))
        drop = {im["id"] for im in coco["images"] if im["file_name"] in names}
        coco["images"] = [im for im in coco["images"] if im["id"] not in drop]
        coco["annotations"] = [a for a in coco["annotations"] if a["image_id"] not in drop]
        ap.write_text(json.dumps(coco), encoding="utf-8")
        n += len(drop)
        for name in names:
            (dataset / "images" / split / name).unlink(missing_ok=True)
            gone_rel.add(f"images/{split}/{name}")
    mp = dataset / "manifest.csv"
    if mp.exists() and gone_rel:
        with mp.open(newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            fields, rows = rd.fieldnames, [r for r in rd if r["image"] not in gone_rel]
        with mp.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    return n


# ---- test split ---------------------------------------------------------------------------------

def resolve_images(testset_dir, raw_root) -> list[tuple[dict, Path]]:
    """(manifest row, local image path) for every row whose image exists under raw/."""
    out = []
    for r in read_manifest(Path(testset_dir) / "manifest.csv"):
        p = Path(raw_root) / r["raw"]
        if p.is_file():
            out.append((r, p))
    return out


def testset_samples(testset_dir, raw_root, catalog):
    """wl.intake.Sample per test image (for intake's dedupe: test wins)."""
    from PIL import Image

    from .catalog import class_index
    from .intake import Sample

    idx = class_index(catalog)
    out = []
    for r, p in resolve_images(testset_dir, raw_root):
        lbl = load_labels(Path(testset_dir) / "labels" / f"{Path(r['file']).stem}.json")
        with Image.open(p) as im:
            W, H = im.size
        boxes = [(idx[b.cls], b.x0 / W, b.y0 / H, (b.x1 - b.x0) / W, (b.y1 - b.y0) / H) for b in lbl.boxes]
        out.append(Sample(str(p), boxes, r["source"], r["licence"], f"{r['title']} by {r['author']} ({r['page'] or r['url']})",
                          group_key=f"testset:{r['file']}"))
    return out


def write_test_split(testset_dir, raw_root, dataset, catalog) -> dict:
    """Replace data/vN test split with testset/: images/test/<file>, labels/test/annotations.json
    (COCO + per-annotation `colour` and `red`, top-level `ignore_regions`), manifest test rows."""
    from PIL import Image

    from .catalog import class_index

    testset_dir, dataset = Path(testset_dir), Path(dataset)
    idx = class_index(catalog)
    img_dir = dataset / "images" / "test"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    img_dir.mkdir(parents=True)
    images, anns, ignores, mrows = [], [], [], []
    missing = 0
    for r in read_manifest(testset_dir / "manifest.csv"):
        src = Path(raw_root) / r["raw"]
        if not src.is_file():
            missing += 1
            continue
        lbl = load_labels(testset_dir / "labels" / f"{Path(r['file']).stem}.json")
        with Image.open(src) as im:
            if im.size != (lbl.width, lbl.height):
                raise ValueError(f"{r['file']}: image is {im.size}, labels are for {(lbl.width, lbl.height)}")
        shutil.copyfile(src, img_dir / r["file"])
        iid = len(images) + 1
        images.append({"id": iid, "file_name": r["file"], "width": lbl.width, "height": lbl.height})
        for b in lbl.boxes:
            w, h = b.x1 - b.x0, b.y1 - b.y0
            anns.append({"id": len(anns) + 1, "image_id": iid, "category_id": idx[b.cls], "bbox": [b.x0, b.y0, w, h],
                         "area": w * h, "iscrowd": 0, "colour": b.colour, "red": is_red(b.cls, b.colour, catalog)})
        for g in lbl.ignore:
            ignores.append({"image_id": iid, "bbox": [g.x0, g.y0, g.x1 - g.x0, g.y1 - g.y0], "note": g.note})
        mrows.append({"image": f"images/test/{r['file']}", "source": r["source"], "licence": r["licence"],
                      "attribution": f"{r['title']} by {r['author']} ({r['page'] or r['url']})", "split": "test",
                      "classes": ";".join(str(c) for c in sorted({idx[b.cls] for b in lbl.boxes}))})
    lab = dataset / "labels" / "test"
    lab.mkdir(parents=True, exist_ok=True)
    names = list(idx)
    (lab / "annotations.json").write_text(json.dumps({
        "images": images, "annotations": anns, "ignore_regions": ignores,
        "categories": [{"id": i, "name": n} for i, n in enumerate(names)]}), encoding="utf-8")
    mp = dataset / "manifest.csv"
    keep, fields = [], ["image", "source", "licence", "attribution", "split", "classes"]
    if mp.exists():
        with mp.open(newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            fields = rd.fieldnames or fields
            keep = [x for x in rd if x["split"] != "test"]
    with mp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(keep + mrows)
    return {"images": len(images), "boxes": len(anns), "ignore_regions": len(ignores), "missing_images": missing}
