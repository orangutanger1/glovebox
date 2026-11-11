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

