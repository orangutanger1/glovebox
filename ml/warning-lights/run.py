"""Warning light reader pipeline, one entry point.

    python run.py <step> [--config config.yaml]

Steps: catalog | intake | synth | testset | train | eval | export.
Only `catalog` exists so far; the others exit 2.
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
STEPS = ("catalog", "intake", "synth", "testset", "train", "eval", "export")


def load_config(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if int(cfg.get("train", {}).get("workers", 0)) > 4:
        raise SystemExit("config: train.workers must be 4 or fewer on this machine")
    return cfg


def seed_everything(seed: int) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass


def step_catalog(cfg: dict) -> int:
    from wl.catalog import load_catalog, render_ts

    catalog = load_catalog(HERE / cfg["catalog"]["classes"])
    out = (HERE / cfg["catalog"]["ts_out"]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_ts(catalog), encoding="utf-8")
    print(f"catalog: {len(catalog)} symbols -> {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=STEPS)
    ap.add_argument("--config", type=Path, default=HERE / "config.yaml")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    seed_everything(int(cfg["seed"]))
    if args.step == "catalog":
        return step_catalog(cfg)
    print(f"{args.step}: not implemented yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
