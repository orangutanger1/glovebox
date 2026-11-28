"""Camera-realism augmentation: colour is protected, flips are class-aware, val/test are never touched."""

import colorsys
import hashlib
import json
import random
import re
from pathlib import Path

import albumentations as A
import numpy as np
import pytest
import yaml
from PIL import Image

from wl.augment import (FilledOpticalDistortion, MIN_VISIBILITY, augment, augment_arrays, augment_dataset, build_pipeline,
                        flat_transforms, keypoint_params, visible_boxes, _letterbox_only)
from wl.catalog import load_catalog
from wl.intake import Sample

ROOT = Path(__file__).resolve().parents[1]
CATALOG = load_catalog(ROOT / "classes.yaml")
SAFE = [i for i, s in enumerate(CATALOG) if s.flip_safe]
UNSAFE = [i for i, s in enumerate(CATALOG) if not s.flip_safe]
FORBIDDEN = {"ToGray", "ChannelShuffle", "ChannelDropout", "RGBShift", "FancyPCA", "Solarize", "Equalize",
             "ToSepia", "InvertImg", "ColorJitter", "HueSaturationValue", "ISONoise", "Posterize", "RandomToneCurve",
             "ToRGB", "ChannelDropout"}


def _hue_deg(rgb: np.ndarray) -> np.ndarray:
    import cv2
    hsv = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2HSV_FULL)  # hue 0..255 -> degrees
    return hsv[..., 0].astype(np.float32) * 360.0 / 256.0


def test_hue_shift_capped():
    """A pure red patch through 500 pipeline draws (white balance, noise, blur, JPEG, glare...)
    keeps its hue within 5 degrees of red."""
    pipe = build_pipeline({"out_size": 320})
    img = np.zeros((200, 200, 3), np.uint8)
    img[60:140, 60:140] = (255, 0, 0)
    rng = random.Random(7)
    worst = 0.0
    for _ in range(500):
        out, _ = augment_arrays(img, [], pipe, rng)
        o = out.astype(int)
        # saturated, red-dominant, not too dark: the patch itself (not lens fringes on the grey letterbox)
        mask = (o[..., 0] >= 40) & (o[..., 0] - np.maximum(o[..., 1], o[..., 2]) >= 0.8 * o[..., 0])
        if mask.sum() < 50:
            continue
        h = _hue_deg(out)[mask]
        dev = np.minimum(h, 360 - h)  # distance from red (0 deg)
        worst = max(worst, float(np.percentile(dev, 90)))
        assert abs(float(np.median(np.where(h > 180, h - 360, h)))) <= 5.0
    assert worst <= 5.0, worst


def test_hue_shift_capped_amber():
    """Amber (about 40 degrees) must not slide to yellow or orange-red beyond 5 degrees either."""
    pipe = build_pipeline({"out_size": 320})
    img = np.zeros((200, 200, 3), np.uint8)
    img[60:140, 60:140] = (255, 170, 0)
    rng = random.Random(11)
    base = _hue_deg(np.array([[[255, 170, 0]]], np.uint8))[0, 0]
    for _ in range(300):
        out, _ = augment_arrays(img, [], pipe, rng)
        o = out.astype(int)
        m = (o[..., 0] >= 60) & (o[..., 1] >= 20) & (o[..., 0] - o[..., 2] >= 60) & (o[..., 2] < o[..., 1])
        if m.sum() < 50:
            continue
        assert abs(float(np.median(_hue_deg(out)[m])) - base) <= 5.0


def test_no_grayscale_or_channel_shuffle_in_pipeline():
    pipe = build_pipeline()
    names = {type(t).__name__ for t in flat_transforms(pipe)}
    assert len(names) > 12
    assert not names & FORBIDDEN, names & FORBIDDEN
    for t in flat_transforms(pipe):
        # any stock colour op that exposes a hue limit must stay within 5 degrees
        for attr in ("hue_shift_limit", "hue"):
            if hasattr(t, attr):
                raise AssertionError(f"{type(t).__name__} has a hue knob; use the capped wl transform")
    assert MIN_VISIBILITY == 0.6


def _asym(n=320):
    img = np.zeros((n, n, 3), np.uint8)
    img[:, : n // 3] = (250, 250, 250)
    img[:, n // 3: n // 2] = (200, 30, 30)
    return img


def _only_flip(p_flip):
    zero = {k: 0.0 for k in ("perspective", "affine", "crop", "motion_blur", "defocus", "lens", "vignette",
                             "chromatic", "tone", "white_balance", "color", "glare", "sun", "noise", "jpeg",
                             "downscale", "moire")}
    zero["flip"] = p_flip
    return {"out_size": 320, "p": zero}


def test_flip_only_when_all_flip_safe():
    pipe = build_pipeline(_only_flip(0.5))
    img = _asym()
    rng = random.Random(3)
    for _ in range(500):
        bad = [(UNSAFE[0], 0.05, 0.4, 0.1, 0.1), (SAFE[0], 0.6, 0.4, 0.1, 0.1)]
        out, boxes = augment_arrays(img, bad, pipe, rng)
        assert np.array_equal(out, img)
        assert [tuple(round(v, 4) for v in b) for b in boxes] == [tuple(round(v, 4) for v in b) for b in bad]
    flipped = 0
    for _ in range(200):
        out, boxes = augment_arrays(img, [(SAFE[0], 0.05, 0.4, 0.1, 0.1)], pipe, rng)
        if not np.array_equal(out, img):
            flipped += 1
            assert np.array_equal(out, img[:, ::-1])
            assert boxes[0][1] == pytest.approx(0.85, abs=1e-3)
    assert 60 < flipped < 140


def _track(transforms, boxes_px, size=200, use_mask=False):
    """Run corner keypoints of pixel boxes (x, y, w, h) through `transforms`; return visible_boxes()."""
    t = A.Compose(transforms, keypoint_params=keypoint_params())
    kps = []
    for x, y, w, h in boxes_px:
        kps += [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    r = t(image=np.zeros((size, size, 3), np.uint8), keypoints=kps, mask=np.ones((size, size), np.uint8))
    pts = [tuple(k[:2]) for k in r["keypoints"]]
    h, w = r["image"].shape[:2]  # Crop shrinks the frame
    return visible_boxes([pts[4 * i: 4 * i + 4] for i in range(len(boxes_px))], (w, h),
                         valid=r["mask"] if use_mask else None)


def test_boxes_below_60_visible_dropped():
    # single clip: 50% inside dropped, 80% kept, fully inside kept
    r = _track([A.Crop(x_min=0, y_min=0, x_max=100, y_max=100)], [(80, 10, 40, 20), (60, 40, 50, 20), (10, 10, 20, 20)])
    assert r[0] is None and r[1] is not None and r[2] is not None


def test_cumulative_visibility_across_two_clips():
    """x 80..160. Crop to x<140 leaves 75%, then crop to x<120 leaves 67% of what was left, both above 60%
    step by step, but only 50% of the original: dropped. (Per-step filtering kept it.)"""
    two = [A.Crop(x_min=0, y_min=0, x_max=140, y_max=200), A.Crop(x_min=0, y_min=0, x_max=120, y_max=200)]
    assert _track(two, [(80, 50, 80, 40)]) == [None]
    # the same box seen by per-step bbox filtering is kept, which is the bug this replaces
    old = A.Compose(two, bbox_params=A.BboxParams(format="coco", label_fields=["c"], min_visibility=0.6,
                                                   check_each_transform=True))
    assert len(old(image=np.zeros((200, 200, 3), np.uint8), bboxes=[(80, 50, 80, 40)], c=[1])["bboxes"]) == 1
    # 70% cumulative: kept, and the returned box is the visible part
    ok = _track([A.Crop(x_min=0, y_min=0, x_max=150, y_max=200), A.Crop(x_min=0, y_min=0, x_max=136, y_max=200)],
                [(80, 50, 80, 40)])[0]
    assert ok is not None and ok[2] == pytest.approx(136) and ok[0] == pytest.approx(80)


def test_box_over_cropped_away_pixels_dropped():
    """Crop to the left half, then pad back to 200 wide: a box in the right half has its corners inside the
    final frame but no pixels under it. Keypoints alone cannot see that; the content mask does."""
    steps = [A.Crop(x_min=0, y_min=0, x_max=100, y_max=200), A.PadIfNeeded(200, 200, position="top_left",
                                                                          border_mode=0, fill=114)]
    box = [(120, 50, 40, 40)]
    assert _track(steps, box)[0] is not None  # without the mask it looks visible
    assert _track(steps, box, use_mask=True) == [None]
    assert _track(steps, [(20, 50, 40, 40)], use_mask=True)[0] is not None


def test_default_pipeline_keeps_every_box_or_falls_back():
    pipe = build_pipeline({"out_size": 320})
    img = np.full((320, 320, 3), 30, np.uint8)
    boxes = [(SAFE[0], 0.02 + 0.1 * i, 0.05 + 0.08 * (i % 5), 0.06, 0.06) for i in range(8)]
    rng = random.Random(2)
    for _ in range(40):
        _, out = augment_arrays(img, boxes, pipe, rng)
        assert len(out) == len(boxes)


def test_lens_distortion_leaves_no_black_wedges():
    t = A.Compose([FilledOpticalDistortion(distort_limit=(0.3, 0.3), p=1.0)])
    out = t(image=np.full((200, 200, 3), 255, np.uint8))["image"]
    assert out.min() > 0, "uncovered corners must be filled, not black"
    assert (out < 200).any()  # but the distortion did uncover something (grey fill)


def test_boxes_stay_aligned_with_pixels():
    """A bright square with a box on it still sits inside the (geometry-warped) box."""
    pipe = build_pipeline({"out_size": 320, "p": {"noise": 0, "glare": 0, "sun": 0, "moire": 0, "vignette": 0,
                                                  "tone": 0, "downscale": 0, "defocus": 0, "motion_blur": 0,
                                                  "jpeg": 0, "chromatic": 0, "lens": 0, "white_balance": 0}})
    img = np.full((320, 320, 3), 20, np.uint8)
    img[120:160, 140:200] = (255, 0, 0)
    rng = random.Random(5)
    ok = 0
    for _ in range(60):
        out, boxes = augment_arrays(img, [(SAFE[0], 140 / 320, 120 / 320, 60 / 320, 40 / 320)], pipe, rng)
        if not boxes:
            continue
        _, x, y, w, h = boxes[0]
        red = (out[..., 0] > 150) & (out[..., 1] < 80)
        ys, xs = np.where(red)
        if len(xs) < 50:
            continue
        # red pixels' centroid lies inside the box
        cx, cy = xs.mean() / 320, ys.mean() / 320
        assert x - 0.03 <= cx <= x + w + 0.03 and y - 0.03 <= cy <= y + h + 0.03
        ok += 1
    assert ok > 30


def test_augment_sample_roundtrip(tmp_path):
    img = Image.fromarray(_asym(400))
    p = tmp_path / "a.jpg"
    img.save(p)
    s = Sample(str(p), [(SAFE[0], 0.05, 0.4, 0.1, 0.1)], "src", "CC0", "me", group_key="g1")
    out = augment(s, build_pipeline(), random.Random(1), tmp_path / "o")
    assert Path(out.image_path).is_file() and out.licence == "CC0" and out.group_key == "g1"
    assert out.source == "src" and out.attribution == "me"
    assert all(0 <= b[1] <= 1 and 0 <= b[2] <= 1 and b[1] + b[3] <= 1.001 for b in out.boxes)


def test_letterbox_only_fallback_top_left():
    img = np.zeros((100, 200, 3), np.uint8)
    out, boxes = _letterbox_only(img, [(1, 0.0, 0.0, 0.5, 0.5)], 320)
    assert out.shape == (320, 320, 3)
    assert boxes[0][1:] == pytest.approx((0.0, 0.0, 0.5, 0.25))


def _fixture(root: Path):
    rng = np.random.default_rng(0)
    names = [f"c{i}" for i in range(len(CATALOG))]
    rows = []
    for split, n in (("train", 3), ("val", 2), ("test", 2)):
        (root / "images" / split).mkdir(parents=True)
        (root / "labels" / split).mkdir(parents=True)
        images, anns = [], []
        for i in range(n):
            rel = f"f{split}{i}.jpg"
            Image.fromarray(rng.integers(0, 255, (240, 320, 3), dtype=np.uint8)).save(root / "images" / split / rel)
            images.append({"id": i + 1, "file_name": rel, "width": 320, "height": 240})
            anns.append({"id": i + 1, "image_id": i + 1, "category_id": SAFE[0], "bbox": [100, 80, 60, 40],
                         "area": 2400, "iscrowd": 0})
            rows.append(f"images/{split}/{rel},fix,CC0,me,{split},{SAFE[0]}")
        (root / "labels" / split / "annotations.json").write_text(json.dumps(
            {"images": images, "annotations": anns, "categories": [{"id": i, "name": n} for i, n in enumerate(names)]}))
    (root / "manifest.csv").write_text("image,source,licence,attribution,split,classes\n" + "\n".join(rows) + "\n")


def _hashes(root: Path):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_val_and_test_untouched(tmp_path):
    import run as runmod
    data = tmp_path / "data"
    _fixture(data / "v1")
    _fixture(data / "v1-synth")
    for d in ("v1-synth/images/val", "v1-synth/images/test"):  # synth is train only; drop the extras
        import shutil
        shutil.rmtree(data / d)
    before = _hashes(data / "v1")
    before_s = _hashes(data / "v1-synth")
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    cfg["paths"]["data"] = str(data)
    cfg["paths"]["runs"] = str(tmp_path / "runs")
    cfg["augment"]["out_size"] = 320
    cfgp = tmp_path / "config.yaml"
    cfgp.write_text(yaml.safe_dump(cfg))
    assert runmod.main(["augment", "--config", str(cfgp), "--workers", "1"]) == 0
    assert _hashes(data / "v1") == before and _hashes(data / "v1-synth") == before_s
    for out in ("v1-aug", "v1-synth-aug"):
        d = data / out
        assert sorted(p.name for p in (d / "images").iterdir()) == ["train"]
        assert sorted(p.name for p in (d / "labels").iterdir()) == ["train"]
        coco = json.loads((d / "labels" / "train" / "annotations.json").read_text())
        assert len(coco["images"]) == 3 and coco["annotations"]
        assert (d / "manifest.csv").read_text().count("\n") == 4


def test_augment_dataset_deterministic(tmp_path):
    _fixture(tmp_path / "src")
    names = [f"c{i}" for i in range(len(CATALOG))]
    a = augment_dataset(tmp_path / "src", tmp_path / "a", {"out_size": 320}, seed=1, names=names, workers=1)
    b = augment_dataset(tmp_path / "src", tmp_path / "b", {"out_size": 320}, seed=1, names=names, workers=2)
    assert a["images"] == b["images"] == 3
    assert _hashes(tmp_path / "a") == _hashes(tmp_path / "b")


def test_paddle_config_hue_cap():
    text = (ROOT / "configs" / "picodet_wl.yml").read_text()
    cfg = yaml.safe_load(text)
    distort = None
    for op in cfg["TrainReader"]["sample_transforms"]:
        if "RandomDistort" in op:
            distort = op["RandomDistort"]
    assert distort is not None
    lo, hi = distort["hue"][:2]
    # PaddleDetection's RandomDistort adds to PIL HSV hue, 0..255 for 360 degrees
    assert max(abs(lo), abs(hi)) * 360 / 256 <= 5.0
    assert any("Mosaic" in op or "mosaic" in str(op).lower() for op in cfg["TrainReader"]["sample_transforms"]) or \
        any("Mosaic" in str(op) for op in cfg["TrainReader"].get("batch_transforms", []))


def test_paddle_run_configs_and_mix(tmp_path):
    from wl.mix import RUNS, build_mix
    base = yaml.safe_load((ROOT / "configs" / "picodet_wl.yml").read_text())
    assert base["num_classes"] == len(CATALOG)
    assert not any("RandomFlip" in op for op in base["TrainReader"]["sample_transforms"])  # flips are class-aware offline
    rd = [op["RandomDistort"] for op in base["TrainReader"]["sample_transforms"] if "RandomDistort" in op][0]
    assert rd["random_channel"] is False
    for run in RUNS:
        c = yaml.safe_load((ROOT / "configs" / f"picodet_wl_{run}.yml").read_text())
        assert c["TrainDataset"]["anno_path"] == f"mix/{run}/train.json"
        chain, seen = c, 0  # every run config descends from picodet_wl.yml; any reader it redefines keeps the rules
        while chain["_BASE_"] != ["picodet_wl.yml"]:
            assert seen < 3 and len(chain["_BASE_"]) == 1 and chain["_BASE_"][0].startswith("picodet_wl_")
            chain, seen = yaml.safe_load((ROOT / "configs" / chain["_BASE_"][0]).read_text()), seen + 1
        for cc in (c, chain):
            ops = (cc.get("TrainReader") or {}).get("sample_transforms") or []
            assert not any("RandomFlip" in op for op in ops)
            assert all(op["RandomDistort"]["random_channel"] is False for op in ops if "RandomDistort" in op)
    data = tmp_path / "data"
    for d in ("v1", "v1-synth", "v1-synth2", "v1-synth3", "v1-synth4", "v1-synth5", "v1-aug", "v1-synth-aug"):
        _fixture(data / d)
    for run, sets in RUNS.items():
        info = build_mix(data, run)
        coco = json.loads((data / "mix" / run / "train.json").read_text())
        every = [int(s.partition("/")[2] or 1) for s in sets]  # "set/k" = every k-th image (stage 2)
        assert info["images"] == sum(-(-3 // k) for k in every) == len(coco["images"])
        assert len({i["id"] for i in coco["images"]}) == len(coco["images"])
        assert all((data / i["file_name"]).is_file() for i in coco["images"])
        assert {a["image_id"] for a in coco["annotations"]} <= {i["id"] for i in coco["images"]}
