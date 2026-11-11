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
.venv/bin/python -I run.py testset [--fetch]       # held-out real test set -> data/v1 test split
.venv/bin/python run.py mix --run stage2           # stage-2 real-heavy mix (v1 + v1-aug + every 4th v1-synth-aug)
python run.py train --run real_only --epochs N     # GPU box only (tools/vast_box.sh); writes runs/<run>/pred_{val,test}
.venv/bin/python run.py eval                       # local: score runs/*/pred_*, gate, runs/best/ (exit 0 pass, 1 fail)
.venv/bin/python run.py export                     # not implemented yet (exit 2)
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


## Held-out real test set (`run.py testset`)

The only set the acceptance gate is judged on (>= 90% red-symbol recall, no red symbol labelled
non-red). Photos only, all from free-licence online sources (no photos taken by hand):

- **Sources.** Wikimedia Commons (search + make/cluster categories) and Openverse (Flickr and others),
  no API keys, plus the 43 test images of the CC BY 4.0 Roboflow projects. `wl/harvest.py` accepts only
  CC0, public domain, CC BY and CC BY-SA; NC, ND, GFDL-only and unknown licences are rejected in code.
  `tools/harvest_testset.py collect|thumbs|score|sheets|fetch` finds, ranks and fetches candidates
  into `raw/testset/` (untracked; read with `python -I`).
- **Committed:** `testset/manifest.csv` (file, source, url, page, author, licence, title, make, raw)
  and `testset/labels/<stem>.json`. Images are not committed; `run.py testset --fetch` re-downloads
  missing ones from the manifest URLs (Roboflow rows come from `raw/<slug>/`, see intake).
- **Labels** are labelme 5.2.1 JSON (`wl/label.py`): one rectangle per **lit** symbol, `label` = class
  id from `classes.yaml`, extra `colour` per shape (observed lit colour: red/amber/green/blue/white),
  top-level `make` and `ignore`. Unlit ghosts are not labelled. `ignore` holds regions that must be
  **don't-care in eval** (Task 6): text lamps (EPC, BRAKE, VSA...), symbols outside the 40 classes,
  lamps that are unreadable, cut off or blown out, display icons, reflections. A detection overlapping
  an ignore region is neither a TP nor an FP. `tools/label_view.py grid|check` renders zoomed crops
  with a pixel grid and draws labels back for verification.
- **Red** (for the gate): class severity `stop`, or lit colour red on a `colour_decides` class
  (brake_system, power_steering, master_warning). The test COCO file carries `colour` and `red` per
  annotation and a top-level `ignore_regions` list.
- **Leak rule (test wins).** `run.py testset` removes every `data/v1` train/val image within 6 phash
  bits of a test image (and its copy in `data/v1-aug`); `run.py intake` puts the test images into
  dedupe first, so they stay removed on rebuild. An augmented copy can drift within 6 bits of a test
  image even when its original did not (one did), so run `testset` again after `augment`. It then
  rewrites the `data/v1` test split from `testset/` and writes `runs/testset/stats.json`.
- **One photo, one entry.** Openverse returns Flickr uploads that are also mirrored on Commons; `testset`
  reports any two test images within 2 phash bits (`find_repeats`) and a test fails until one is dropped.


## Training and the acceptance gate (`run.py train`, `run.py eval`)

- **Where:** a rented vast.ai GPU (offer ranked by full cost: GPU + storage + bandwidth), image
  `paddlepaddle/paddle:3.0.0-gpu-cuda11.8-cudnn8.9-trt8.6`, PaddleDetection v2.8.1 cloned on the box.
  `tools/vast_box.sh setup|smoke|full|stage2` runs there in tmux from an unpacked tarball of code + `data/`;
  `runs/` is rsynced back and the instance destroyed. Log and costs: `RESULTS.md`.
- **`wl/train.py`:** seeds PaddleDetection (`set_random_seed(config seed)`), writes a derived config per run
  with the epoch schedule (cosine LR over the run, static assigner for the first third, mosaic off for the
  last sixth), trains with `--eval` on `data/v1` val (best_model by val COCO mAP), then saves best_model's
  COCO predictions on val and test (`runs/<run>/pred_{val,test}/bbox.json`).
- **`wl/evaluate.py`:** mAP@0.5, red recall and red → non-red on the test set, with `ignore` regions as
  don't-care; per-class thresholds tuned on **val only**; `confusion.png` and `worst20.png` per run.
  Decision = `gate()` (red recall >= 0.90 and zero red → non-red) on the full test set **and** red recall
  >= 0.90 on the harvested photos alone (non-Roboflow). Rules are in the module docstring.
- **Input 416**, not 320: harvested test symbols are a median 2.9% of the long side (about 12 px at 416).
- `TrainDataset.data_fields` has no `is_crowd`: in v2.8.1 `PadResize` drops sub-pixel boxes without
  dropping their `is_crowd`, which crashes `PadGT`.
