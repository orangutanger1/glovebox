# Warning light reader: detector pipeline (Part A)

Builds the on-device PP-PicoDet dashboard-symbol detector. Design:
`docs/superpowers/specs/2026-11-10-warning-light-reader-design.md`.

## Setup

```sh
/home/myen/miniforge3/bin/python3.10 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -c "import paddle; paddle.utils.run_check()"
```

- **Local venv is CPU only** (`paddlepaddle==3.0.0`): tests, data prep and
  ONNX export. Dataloader workers stay at 4 or fewer (7 GB RAM).
- **Training runs on rented vast.ai GPUs** inside the official Paddle GPU
  docker image at the same version, `paddlepaddle/paddle:3.0.0-gpu-cuda11.8-cudnn8.9-trt8.6`
  (pin: `paddlepaddle-gpu==3.0.0`), not on the local GTX 1080.
- **PaddleDetection** is pinned at tag `v2.8.1`
  (commit `59d5f5ebebc2a380f5f07dd413a056b75af01f2a`) and cloned where it is
  needed; it is not installed here.
- No Ultralytics or other AGPL code anywhere in this pipeline.

## Steps

One entry point; every step reads `config.yaml` and its global `seed`.

```sh
.venv/bin/python run.py catalog   # classes.yaml -> src/warnings/catalog.ts
.venv/bin/python -I run.py intake                  # real data -> data/v1
.venv/bin/python -I run.py synth --count 500       # synthetic -> data/v1-synth
.venv/bin/python -I run.py augment                 # camera-realism train copies -> data/v1-aug, data/v1-synth-aug
.venv/bin/python run.py mix --run real_synth_aug   # one COCO train file per run -> data/mix/<run>/train.json
.venv/bin/python run.py testset|train|eval|export   # not implemented yet (exit 2)
```

## Symbol catalog

`classes.yaml` is the single source of truth for the detector's classes (the
class index is the file order) and for the app's `src/warnings/catalog.ts`,
which is generated and committed. Never edit the TS by hand: change the YAML,
run `run.py catalog`, commit both. A test fails if they drift.

Each symbol's meaning and severity were checked against owner's manuals from
at least two makes (`sources`); where they disagree, the more urgent level
wins. User-facing copy is not here; it lives in the app's i18n catalogs.

## Synthetic composites (`run.py synth`)

Lit dashboard symbols composited onto instrument-cluster backgrounds
(`wl/symbols.py`, `wl/lit.py`, `wl/backgrounds.py`, `wl/compose.py`).

- **Storage and selection.** Synthetic images go to `data/v1-synth/`
  (`images/train/`, `labels/train/annotations.json` in COCO with the same
  category ids, `manifest.csv` with source `synthetic`), a sibling of the real
  `data/v1/`. Synthetic data is train only. `real_only` trains on `data/v1`;
  `real_synth` adds `data/v1-synth/labels/train` to the train set. `intake`
  rebuilds `data/v1` without touching it, and `synth` rebuilds only `v1-synth`.
- **Determinism.** Image *i* is drawn from rng seed `(seed, i)`, so the same
  config seed gives byte-identical files for any `--workers` count.
- **Symbol art** (`art/`): `index.yaml` lists 2-4 style variants per class
  (an SVG plus `plain | bold | thin | outline | plus_off`). SVGs come from
  Wikimedia Commons "Category:Dashboard SVG icons" (public domain, CC0,
  CC BY-SA), or are own ISO 2575-style redraws made by
  `tools/make_own_art.py` (CC0). Every file is in `art/ART_LICENCES.csv`.
  To add Commons art: download into `raw/art/svg/` with its API metadata in
  `raw/art/svg/meta.json`, add it to `index.yaml`, then
  `.venv/bin/python -I tools/import_art.py` (sanitises, checks: no scripts,
  entities, external refs) copies it into `art/commons/` and rewrites the CSV.
- **Backgrounds:** procedural clusters (analogue, digital, LCD; day and
  night) need no downloads. Five Commons cluster photos (listed under
  `photos:` in `index.yaml` and in `ART_LICENCES.csv`, not committed) are
  fetched to `raw/photos/` by `run.py synth --fetch-photos`; crops skip the
  marked areas that show a lit symbol. No AI-generated imagery.
- **Labels:** one tight box per lit symbol (not its glow), colour only from
  the class's `colours`, width 2-12% of the image. Never labelled: unlit grey
  ghosts, gear letters, lit menu icons/readouts (real non-class symbols:
  fan, heated seat, horn, coffee cup, defrost, cog) and dim upside-down
  reflections. Turn arrows are a class, so they are never lit negatives. A
  non-flip-safe class is never mirrored. Occluders (wheel rim, spoke, hand,
  glare) cover at most 30%; a symbol less than 60% visible loses its box.
- **Licences per image:** `CC0` when only public-domain/CC0/own art and a
  procedural background are used; `CC BY 4.0` or `CC BY-SA 4.0` (BY-SA 3.0
  art is adapted under 4.0) otherwise, with every BY/BY-SA work named in the
  attribution column.
- QA: `runs/synth/contact.jpg` (whole images with boxes) and
  `runs/synth/crops_*.png` (200 random boxes), `runs/synth/stats.json`.

## Tests

```sh
.venv/bin/pytest tests -q
```

`raw/`, `data/`, `runs/` and `.venv/` are untracked.


## Camera-realism augmentation (`run.py augment`)

`wl/augment.py` (albumentations, offline) makes training images look like phone photos: perspective
(up to ~35 degrees), rotation +-15, scale 0.6-1.4, bbox-aware crop, lens distortion, motion/defocus blur,
vignette, chromatic aberration, exposure +-1.5 EV, gamma, contrast, mild white balance, windshield glare,
sun streaks, low-light noise (worse when dark), JPEG 40-95, down-then-up scale, LCD moire. Ranges and
per-transform probabilities are in `config.yaml` under `augment:`. Output is a top-left letterboxed
640 px square (grey 114, same as PaddleDetection `PadResize`), so inference must letterbox too.

- **Colour is protected.** Tonal ops are scalar per-pixel gains (hue unchanged); glare blends toward
  white; hue shift is capped at 3 degrees (hard cap 5); white balance +-5%; saturation 0.85-1.15. No
  grayscale, channel shuffle, RGBShift, ColorJitter, HueSaturationValue, FancyPCA, Solarize, etc.
  (`test_no_grayscale_or_channel_shuffle_in_pipeline`, `test_hue_shift_capped`).
- **Flip** only per image and only if every box's class is `flip_safe`; PaddleDetection's own
  `RandomFlip` is removed from the training config for the same reason.
- **Boxes** are tracked as corner keypoints plus a content mask through the whole geometry chain, so the
  `min_visibility=0.6` rule is cumulative against the original box. A draw that would drop any box is
  redrawn (8 tries), then the photometric-only pipeline is used, so retention is 100% (per class in
  `runs/augment/stats_*.json`).
- **Storage.** `run.py augment [--source real|synth|both]` reads the *train* split of `data/v1` and
  `data/v1-synth` and writes `data/v1-aug` and `data/v1-synth-aug` (train only, one augmented copy per
  image, same licence and attribution in `manifest.csv`). It never writes into the source sets and
  never reads val/test. `run.py intake --augment` / `run.py synth --augment` run it right after the
  step. Deterministic per image for any `--workers`. QA sheets: `runs/augment/contact_{real,synth}.jpg`.
- **Three runs** (`wl/mix.py`, `run.py mix --run NAME` builds `data/mix/NAME/train.json`, paths relative
  to `data/`): `real_only` = `v1`; `real_synth` = `v1` + `v1-synth` (no offline augmentation);
  `real_synth_aug` = `v1-aug` + `v1-synth-aug` (every image replaced by its camera-augmented copy).
  Eval is always `data/v1` val (test for the final score), never augmented.
- **PaddleDetection config** (`configs/`, tag v2.8.1): `picodet_wl.yml` is self-contained (the shared
  model, schedule, online mosaic + low-rate mixup + `RandomDistort` hue +-3 PIL units = 4.2 degrees,
  letterbox); `picodet_wl_{real_only,real_synth,real_synth_aug}.yml` inherit it and only swap
  `TrainDataset.anno_path`. Pass the data root: `-o TrainDataset.dataset_dir=/abs/data
  EvalDataset.dataset_dir=/abs/data/v1`.
- **Paddle versions.** PaddleDetection v2.8.1 (2025-02-14) documents paddle >= 2.3.2 and has no upper
  bound; community reports (issues #9478, #9450) say it trains and exports on paddle 3.0 but export
  breaks on 3.2/3.3. Keep paddle 3.0.0 on the GPU box too.
