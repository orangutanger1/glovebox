"""Warning light reader pipeline, one entry point.

    python run.py <step> [--config config.yaml]

Steps: catalog | intake | synth | testset | train | eval | export.
`catalog` and `intake` exist so far; the others exit 2. Run intake isolated:
    .venv/bin/python -I run.py intake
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


def step_intake(cfg: dict) -> int:
    """Download (if missing), remap, dedupe, split and write data/v1, plus QA contact sheets."""
    import json

    from wl.catalog import class_index, load_catalog
    from wl.contact import contact_sheet
    from wl.dedupe import dedupe_samples
    from wl.intake import build_dataset, check_licence, intake
    from wl.roboflow import download

    catalog = load_catalog(HERE / cfg["catalog"]["classes"])
    names = list(class_index(catalog))
    raw = HERE / cfg["paths"]["raw"]
    runs = HERE / cfg["paths"]["runs"] / "intake"
    runs.mkdir(parents=True, exist_ok=True)
    sources = yaml.safe_load((HERE / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    flip_safe = {i for i, s in enumerate(catalog) if s.flip_safe}
    train, test, report = [], [], {}
    flip_samples, clean_samples = [], []
    for src in sources:
        if src["role"] == "drop":
            print(f"intake: skip {src['name']} (drop: {src['reason'][:70]})")
            continue
        check_licence(src["licence"])
        if not (raw / src["slug"]).exists():
            n = download(src["workspace"], src["project"], int(src["version"]), raw / src["slug"])
            print(f"intake: downloaded {src['name']}: {n} files")
        stats: dict = {}
        samples = intake(src, catalog, raw, stats=stats, drop_partial=src["role"] == "test")
        stats["role"] = src["role"]
        report[src["name"]] = stats
        print(f"intake: {src['name']} [{src['role']}] images {stats['images_kept']}/{stats['images_in']} "
              f"boxes kept {stats['boxes_kept']} dropped {stats['boxes_dropped']}")
        contact_sheet(samples, 200, runs / f"contact_{src['slug']}.png", names, seed=int(cfg["seed"]))
        if src["role"] == "train":
            (flip_samples if src.get("flip_augmented") else clean_samples).extend(samples)
        else:
            test.extend(samples)
    if flip_samples:
        from wl.mirror import TemplateBank, select_variants

        bank = TemplateBank.from_samples(clean_samples, set(range(len(catalog))) - flip_safe, seed=int(cfg["seed"]))
        kept_flip, mst = select_variants(flip_samples, bank, flip_safe, float(cfg["intake"]["mirror_margin"]))
        mst["classes_with_templates"] = sorted(names[c] for c in bank.direct)
        report["_mirror"] = mst
        print(f"intake: flip-augmented sources: {mst['variants_in']} variants -> {mst['kept']} kept "
              f"({mst['dropped_originals']} originals dropped as mirrored/undecidable)")
        flip_samples = kept_flip
    train = clean_samples + flip_samples
    kept, removed, groups = dedupe_samples(train, test)
    print(f"intake: dedupe removed {len(removed)} train images that duplicate test images")
    out = HERE / cfg["paths"]["data"] / "v1"
    if out.exists():
        import shutil

        shutil.rmtree(out)
    info = build_dataset(kept, test, out, catalog, seed=int(cfg["seed"]), groups=groups)
    report["_dataset"] = {"images": info, "removed_by_test_dedupe": len(removed)}
    (runs / "stats.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"intake: wrote {out}: {info}")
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
    if args.step == "intake":
        return step_intake(cfg)
    print(f"{args.step}: not implemented yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
