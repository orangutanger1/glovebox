"""PaddleDetection training and prediction export for the three runs and stage 2 (runs on the GPU box).

    python run.py train --run real_only [--epochs N] [--pd /path/PaddleDetection] [--smoke 200]

* PaddleDetection v2.8.1 is cloned at `--pd` (default `../PaddleDetection` next to this directory) if missing.
* Seeded: `ppdet.engine.set_random_seed(config seed)` runs before PaddleDetection's own tools/train.py.
* Every run trains with `--eval` on data/v1 val (PaddleDetection keeps `best_model` by val COCO mAP), then
  writes COCO-format predictions of best_model for val and test (`--save_prediction_only`) to
  runs/<run>/pred_val/bbox.json and runs/<run>/pred_test/bbox.json, which `run.py eval` scores locally.
* `--smoke N`: 1 epoch on the first N train images (a cut train.json), for throughput and cost checks.
* v640 (`--run v640 --init runs/real_synth/model/best_model`): 640 input + zoom-out, fine-tuned.
* Stage 2 (`--run stage2 --init runs/<winner>/model/best_model`): fine-tune on the real-heavy mix at 0.1x LR.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

RUNS = ("real_only", "real_synth", "real_synth_aug", "stage2", "v640", "v640c", "v640d", "v640e", "v640f", "v640g", "m640")
FINETUNE = ("stage2", "v640", "v640c", "v640d", "v640e", "v640f", "v640g")  # start from trained weights (--init), LR from their own config
SMOKE_MIX = {"stage2": "real_only", "v640": "real_synth"}  # v640c has its own mix


def ensure_paddledetection(pd: Path, repo: str, tag: str) -> Path:
    if not (pd / "tools" / "train.py").exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", tag, repo, str(pd)], check=True)
    return pd


def _launcher(pd: Path, script: str, seed: int) -> list[str]:
    """python -c that seeds paddle/numpy/random, then runs PaddleDetection's tools/<script> as __main__."""
    code = (f"import sys, runpy; sys.path.insert(0, {str(pd)!r}); "
            f"from ppdet.engine import set_random_seed; set_random_seed({seed}); "
            f"sys.argv = [{script!r}] + sys.argv[1:]; "
            f"runpy.run_path({str(pd / 'tools' / script)!r}, run_name='__main__')")
    return [sys.executable, "-c", code]


def smoke_subset(data: Path, run: str, n: int) -> str:
    """A train.json with the first n images of the run's mix; returns its path relative to data/."""
    src = data / "mix" / run / "train.json"
    coco = json.loads(src.read_text(encoding="utf-8"))
    ims = coco["images"][:: max(1, len(coco["images"]) // n)][:n]
    keep = {i["id"] for i in ims}
    coco = {**coco, "images": ims, "annotations": [a for a in coco["annotations"] if a["image_id"] in keep]}
    out = data / "mix" / f"{run}_smoke" / "train.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(coco), encoding="utf-8")
    return str(out.relative_to(data))


def schedule(epochs: int, base_lr: float, warmup_steps: int = 300) -> dict:
    """Epoch-dependent keys of picodet_wl.yml for a schedule of `epochs` (same proportions as the 120-epoch
    base: static ATSS assigner for the first third, mosaic/mixup off for the last ~1/6)."""
    return {"epoch": epochs, "snapshot_epoch": max(1, min(5, epochs // 10)),
            "LearningRate": {"base_lr": base_lr, "schedulers": [
                {"name": "CosineDecay", "max_epochs": epochs},
                {"name": "LinearWarmup", "start_factor": 0.1, "steps": warmup_steps}]},
            "PicoHeadV2": {"static_assigner_epoch": epochs // 3},
            "TrainReader": {"mosaic_epoch": epochs - max(1, epochs // 6)}}


def derived_config(base_conf: Path, out: Path, keys: dict) -> Path:
    """A config that inherits base_conf and overrides `keys` (PaddleDetection merges dicts recursively and
    replaces lists, so the scheduler list is given whole)."""
    import yaml

    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{base_conf.stem}.yml"  # same stem, so weights land in <save_dir>/<stem>/
    p.write_text(yaml.safe_dump({"_BASE_": [str(base_conf.resolve())], **keys}, sort_keys=False), encoding="utf-8")
    return p


def train_run(here: Path, cfg: dict, run: str, *, pd: Path, epochs: int | None = None, smoke: int | None = None,
              init: str | None = None, workers: int = 8, base_lr: float | None = None,
              extra: list[str] | None = None, use_gpu: bool = True) -> dict:
    """Train one run, then write best_model predictions for val and test. Returns an info dict."""
    import yaml

    if run not in RUNS:
        raise ValueError(f"run must be one of {RUNS}")
    data = (here / cfg["paths"]["data"]).resolve()
    out = (here / cfg["paths"]["runs"] / (run if not smoke else f"smoke_{run}")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    pd = ensure_paddledetection(pd, cfg["paddledetection"]["repo"], cfg["paddledetection"]["tag"])
    seed = int(cfg["seed"])
    base = here / "configs" / f"picodet_wl_{run}.yml"
    lr0 = yaml.safe_load((here / "configs" / "picodet_wl.yml").read_text())["LearningRate"]["base_lr"]
    if run in FINETUNE:
        lr0 = yaml.safe_load(base.read_text())["LearningRate"]["base_lr"]
    keys = schedule(1 if smoke else int(epochs or 120), float(base_lr or lr0),
                    warmup_steps=20 if smoke else (100 if run in FINETUNE else 300))
    if run in FINETUNE:
        keys["PicoHeadV2"]["static_assigner_epoch"] = 0  # starts from trained weights: task-aligned from epoch 0
    conf = derived_config(base, out / "config", keys)
    opts = [f"TrainDataset.dataset_dir={data}", f"EvalDataset.dataset_dir={data / 'v1'}",
            f"save_dir={out / 'model'}", f"worker_num={workers}", f"use_gpu={str(use_gpu).lower()}"]
    if smoke:
        opts += [f"TrainDataset.anno_path={smoke_subset(data, SMOKE_MIX.get(run, run), smoke)}"]
    if init:
        # absolute: PaddleDetection runs with cwd = its checkout, so a relative runs/... path would not resolve
        opts += [f"pretrain_weights={str(Path(init).resolve()).removesuffix('.pdparams')}"]
    opts += list(extra or [])
    log = out / "train.log"
    t0 = time.time()
    with log.open("w") as f:
        subprocess.run(_launcher(pd, "train.py", seed) + ["-c", str(conf), "--eval", "-o", *opts],
                       cwd=pd, stdout=f, stderr=subprocess.STDOUT, check=True)
    info = {"run": run, "seconds": round(time.time() - t0, 1), "opts": opts, "schedule": keys}
    best = find_weights(out)
    info["weights"] = str(best)
    for split in ("val", "test"):
        info[f"pred_{split}"] = predict(cfg, pd, conf, best, data, out / f"pred_{split}", split, workers, use_gpu)
    (out / "train_info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


def find_weights(run_dir: Path) -> Path:
    """best_model.pdparams of a run (v2.8.1 saves straight into save_dir; older layouts use a config subdir),
    else the newest checkpoint."""
    model = Path(run_dir) / "model"
    for p in (model / "best_model.pdparams", *model.glob("*/best_model.pdparams")):
        if p.exists():
            return p
    finals = sorted(model.rglob("*.pdparams"), key=lambda q: q.stat().st_mtime)
    return finals[-1] if finals else model / "best_model.pdparams"


def predict(cfg: dict, pd: Path, conf: Path, weights: Path, data: Path, out: Path, split: str,
            workers: int = 8, use_gpu: bool = True) -> str:
    """COCO results (bbox.json) of `weights` on data/v1 <split>."""
    out.mkdir(parents=True, exist_ok=True)
    opts = [f"weights={str(weights).removesuffix('.pdparams')}", f"EvalDataset.dataset_dir={data / 'v1'}",
            f"EvalDataset.image_dir=images/{split}", f"EvalDataset.anno_path=labels/{split}/annotations.json",
            f"worker_num={min(workers, 4)}", f"use_gpu={str(use_gpu).lower()}"]
    with (out / "eval.log").open("w") as f:
        subprocess.run(_launcher(pd, "eval.py", int(cfg["seed"])) + ["-c", str(conf), "--save_prediction_only",
                       "--output_eval", str(out), "-o", *opts], cwd=pd, stdout=f, stderr=subprocess.STDOUT, check=True)
    res = out / "bbox.json"
    if not res.exists():
        raise RuntimeError(f"no predictions written to {res}; see {out / 'eval.log'}")
    return str(res)


def copy_best(src_weights: Path, dst: Path) -> Path:
    dst.mkdir(parents=True, exist_ok=True)
    for ext in (".pdparams", ".pdema", ".pdopt"):
        p = src_weights.with_suffix(ext)
        if p.exists():
            shutil.copy2(p, dst / f"best_model{ext}")
    return dst / "best_model.pdparams"
