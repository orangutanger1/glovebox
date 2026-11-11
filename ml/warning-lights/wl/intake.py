"""Real-data intake: Roboflow COCO exports -> our class list -> a dataset version.

Downloads are untrusted data in raw/<source>/. This module only parses JSON and
opens images through Pillow; it never executes anything from raw/. Run it with
`python -I`.
"""

from __future__ import annotations

import json
import os
import random
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import class_index
from .dedupe import phash_groups
from .manifest import write_manifest
from .mirror import stem_of

_OK_LICENCES = re.compile(r"^(CC BY( 4\.0)?|CC BY-SA( 4\.0)?|CC0( 1\.0)?|Public Domain)$", re.IGNORECASE)
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass
class Sample:
    image_path: str
    boxes: list  # (cls_id, x, y, w, h), normalised, x/y = top-left
    source: str
    licence: str
    attribution: str
    group_key: str = ""  # original image: same key = augmented copies of one picture


def check_licence(licence: str) -> str:
    """Only CC BY 4.0, CC BY-SA, CC0 and public domain are accepted."""
    if not _OK_LICENCES.match((licence or "").strip()):
        raise ValueError(f"licence {licence!r} is not accepted (need CC BY 4.0, CC BY-SA, CC0 or public domain)")
    return licence.strip()


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s).lower()).strip()


_FILLER = {"light", "lights", "lamp", "warning", "indicator", "symbol", "icon", "the"}


def _keys(name: str) -> set[str]:
    n = _norm(name)
    stripped = " ".join(w for w in n.split() if w not in _FILLER)
    return {k for k in (n, stripped) if k}


def remap(name: str, catalog) -> str | None:
    """Class name used by a source -> our class id, or None. Matches each symbol's id and
    names_seen after normalising case, punctuation, hyphens, underscores and spaces (also
    ignoring filler words like light/warning/indicator). A name that matches two
    different classes is ambiguous and returns None."""
    want = _keys(name)
    if not want:
        return None
    hits = set()
    for s in catalog:
        have = set()
        for alias in (s.id, *s.names_seen):
            have |= _keys(alias)
        if want & have:
            hits.add(s.id)
    # prefer exact full-name hits over filler-stripped ones when both exist
    if len(hits) > 1:
        full = _norm(name)
        exact = {s.id for s in catalog if full in {_norm(a) for a in (s.id, *s.names_seen)}}
        if len(exact) == 1:
            return next(iter(exact))
        return None
    return next(iter(hits)) if hits else None


def intake(source: dict, catalog, raw_root, stats: dict | None = None, drop_partial: bool = False,
           drop_unmapped: bool = False) -> list[Sample]:
    """Read raw/<slug>/**/_annotations.coco.json (all Roboflow splits pooled) into Samples.
    Unsupported class names: that box is dropped. Images left with no box are skipped.
    drop_unmapped (used for train sources): skip any image holding a box of a class we do not map, so no
    lit lamp is left in a training image unlabelled (the model would learn it as background).
    drop_partial (used for test sources): also skip any image that lost a box, so the held-out
    set never contains a visible but unlabelled symbol."""
    check_licence(source["licence"])
    idx = class_index(catalog)
    st = stats if stats is not None else {}
    for k, v in (("images_in", 0), ("images_kept", 0), ("boxes_kept", 0), ("boxes_dropped", 0)):
        st.setdefault(k, v)
    st.setdefault("unmapped", {})
    st.setdefault("per_class", {})
    base = Path(raw_root) / source["slug"]
    out: list[Sample] = []
    for jpath in sorted(base.rglob("_annotations.coco.json")):
        coco = json.loads(jpath.read_text(encoding="utf-8"))
        cats = {c["id"]: c["name"] for c in coco.get("categories", [])}
        cache: dict = {}
        by_img: dict = {}
        for a in coco.get("annotations", []):
            by_img.setdefault(a["image_id"], []).append(a)
        for im in coco.get("images", []):
            st["images_in"] += 1
            path = jpath.parent / im["file_name"]
            if path.suffix.lower() not in IMG_EXT or not path.is_file():
                continue
            W, H = float(im["width"]), float(im["height"])
            boxes = []
            lost = 0
            unmapped_here = 0
            for a in by_img.get(im["id"], []):
                name = cats.get(a["category_id"], "")
                cid = cache.get(name)
                if cid is None:
                    m = remap(name, catalog)
                    cid = cache[name] = idx[m] if m else -1
                x, y, w, h = a["bbox"]
                x0, y0, x1, y1 = max(x, 0.0), max(y, 0.0), min(x + w, W), min(y + h, H)
                if cid < 0:
                    lost += 1
                    unmapped_here += 1
                    st["boxes_dropped"] += 1
                    st["unmapped"][name] = st["unmapped"].get(name, 0) + 1
                    continue
                if x1 - x0 < 2 or y1 - y0 < 2:
                    lost += 1
                    st["boxes_dropped"] += 1
                    st["unmapped"]["<degenerate box>"] = st["unmapped"].get("<degenerate box>", 0) + 1
                    continue
                boxes.append((cid, x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H))
                st["boxes_kept"] += 1
                st["per_class"][cid] = st["per_class"].get(cid, 0) + 1
            if drop_unmapped and unmapped_here:
                st["images_skipped_unmapped"] = st.get("images_skipped_unmapped", 0) + 1
                continue
            if drop_partial and lost:
                st["images_skipped_partial"] = st.get("images_skipped_partial", 0) + 1
                continue
            if boxes:
                st["images_kept"] += 1
                out.append(Sample(str(path), boxes, source["name"], source["licence"], source["attribution"],
                                  group_key=f"{source['slug']}:{stem_of(str(path))}"))
    return out


def _coco(split_samples, names, rel_names, sizes):
    images, anns = [], []
    aid = 1
    for i, s in enumerate(split_samples, 1):
        w, h = sizes[s.image_path]
        images.append({"id": i, "file_name": rel_names[s.image_path], "width": w, "height": h})
        for cid, x, y, bw, bh in s.boxes:
            anns.append({"id": aid, "image_id": i, "category_id": cid, "bbox": [x * w, y * h, bw * w, bh * h],
                         "area": bw * w * bh * h, "iscrowd": 0})
            aid += 1
    return {"images": images, "annotations": anns,
            "categories": [{"id": i, "name": n} for i, n in enumerate(names)]}


def build_dataset(train, test, out, catalog, seed: int, groups=None, val_frac: float = 0.1) -> dict:
    """Write data/vN: images/{split}, labels/{split}/annotations.json (COCO), manifest.csv.
    Val = val_frac of train, chosen by whole near-duplicate groups, seeded."""
    from PIL import Image

    out = Path(out)
    if groups is None:
        groups = phash_groups([s.image_path for s in train], keys=[s.group_key or s.image_path for s in train])
    by_path = {s.image_path: s for s in train}
    tgroups = [[by_path[p] for p in g if p in by_path] for g in groups]
    tgroups = [g for g in tgroups if g]
    rng = random.Random(seed)
    order = list(range(len(tgroups)))
    rng.shuffle(order)
    target = round(val_frac * len(train))
    val_ids: set[int] = set()
    n_val = 0
    for gi in order:
        if n_val >= target:
            break
        val_ids.add(gi)
        n_val += len(tgroups[gi])
    split_of: dict[str, str] = {}
    for gi, g in enumerate(tgroups):
        for s in g:
            split_of[s.image_path] = "val" if gi in val_ids else "train"
    for s in test:
        split_of[s.image_path] = "test"
    names = list(class_index(catalog))
    slugs: dict[str, str] = {}
    rel_names: dict[str, str] = {}
    sizes: dict[str, tuple] = {}
    manifest_rel: dict[str, str] = {}
    buckets: dict[str, list] = {"train": [], "val": [], "test": []}
    ordered = [s for g in tgroups for s in g] + list(test)
    for n, s in enumerate(ordered):
        sp = split_of[s.image_path]
        slug = slugs.setdefault(s.source, re.sub(r"[^a-z0-9]+", "-", s.source.lower()).strip("-") or "src")
        ext = Path(s.image_path).suffix.lower()
        rel = f"{slug}_{n:06d}{ext}"
        dst = out / "images" / sp / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(s.image_path, dst)
        with Image.open(dst) as im:
            sizes[s.image_path] = im.size
        rel_names[s.image_path] = rel
        manifest_rel[s.image_path] = f"images/{sp}/{rel}"
        buckets[sp].append(s)
    info: dict = {}
    for sp, ss in buckets.items():
        lab = out / "labels" / sp
        lab.mkdir(parents=True, exist_ok=True)
        (lab / "annotations.json").write_text(json.dumps(_coco(ss, names, rel_names, sizes)), encoding="utf-8")
        info[sp] = len(ss)
    write_manifest(ordered, split_of, out / "manifest.csv", rel_to=manifest_rel)
    return info
