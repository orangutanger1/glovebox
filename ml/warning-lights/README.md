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
.venv/bin/python run.py intake|synth|testset|train|eval|export   # not implemented yet (exit 2)
```

## Symbol catalog

`classes.yaml` is the single source of truth for the detector's classes (the
class index is the file order) and for the app's `src/warnings/catalog.ts`,
which is generated and committed. Never edit the TS by hand: change the YAML,
run `run.py catalog`, commit both. A test fails if they drift.

Each symbol's meaning and severity were checked against owner's manuals from
at least two makes (`sources`); where they disagree, the more urgent level
wins. User-facing copy is not here; it lives in the app's i18n catalogs.

## Tests

```sh
.venv/bin/pytest tests -q
```

`raw/`, `data/`, `runs/` and `.venv/` are untracked.
