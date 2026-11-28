"""Warning light reader pipeline, one entry point.

    python run.py <step> [--config config.yaml]

Steps: catalog | intake | synth | augment | mix | testset | train | eval | export.
`export` is not implemented yet (exit 2). `train` runs on the GPU box; `eval` scores its predictions locally
(exit 0 when the acceptance gate passes, 1 when it fails). Run data steps isolated:
    .venv/bin/python -I run.py intake
    .venv/bin/python -I run.py synth --count 500
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
STEPS = ("catalog", "intake", "synth", "augment", "mix", "testset", "train", "eval", "export")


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

    att = cfg["catalog"].get("attributions")
    if att:
        from wl.attributions import collect, load_sources, render_ts as render_att

        manifests = [HERE / m for m in att["manifests"] if (HERE / m).exists()]
        items = collect(manifests, HERE / att["art"], load_sources(HERE / att["sources"]))
        dest = (HERE / att["ts_out"]).resolve()
        dest.write_text(render_att(items), encoding="utf-8")
        print(f"attributions: {len(items)} credits from {len(manifests)} manifests -> {dest}")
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
        samples = intake(src, catalog, raw, stats=stats, drop_partial=src["role"] == "test",
                         drop_unmapped=src["role"] == "train")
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
    testset = HERE / "testset"
    if (testset / "manifest.csv").exists():
        # the committed test set (held-out Roboflow projects + harvested photos) is the test split;
        # its images take part in dedupe, so train near-duplicates of them stay removed (test wins)
        from wl.testset import testset_samples

        test = testset_samples(testset, raw, catalog)
        print(f"intake: test split = testset/ ({len(test)} images with local files)")
    kept, removed, groups = dedupe_samples(train, test)
    print(f"intake: dedupe removed {len(removed)} train images that duplicate test images")
    out = HERE / cfg["paths"]["data"] / "v1"
    if out.exists():
        import shutil

        shutil.rmtree(out)
    info = build_dataset(kept, test, out, catalog, seed=int(cfg["seed"]), groups=groups)
    if (testset / "manifest.csv").exists():
        from wl.testset import write_test_split

        info["test"] = write_test_split(testset, raw, out, catalog)  # adds colour + ignore regions
    report["_dataset"] = {"images": info, "removed_by_test_dedupe": len(removed)}
    (runs / "stats.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"intake: wrote {out}: {info}")
    return 0


def step_synth(cfg: dict, count: int | None, workers: int | None, fetch: bool) -> int:
    """Synthetic composites -> data/<synth.out> (train only), contact sheets in runs/synth/."""
    import json
    import shutil
    import time

    from wl.catalog import class_index, load_catalog
    from wl.compose import generate
    from wl.contact import contact_sheet, overview_sheet
    from wl.photos import available_photos, fetch_photos

    sc = cfg["synth"]
    catalog = load_catalog(HERE / cfg["catalog"]["classes"])
    names = list(class_index(catalog))
    raw = HERE / cfg["paths"]["raw"]
    if fetch:
        print(f"synth: fetched {fetch_photos(raw / 'photos')} background photos")
    photos = available_photos(raw / "photos")
    print(f"synth: {len(photos)} background photos available (procedural otherwise)")
    # classes the real training data barely covers are drawn more often
    weights = None
    real = HERE / cfg["paths"]["data"] / "v1" / "labels" / "train" / "annotations.json"
    if real.exists():
        counts = [0] * len(catalog)
        for a in json.loads(real.read_text(encoding="utf-8"))["annotations"]:
            counts[a["category_id"]] += 1
        weights = [float(sc["rare_weight"]) if c < int(sc["rare_below"]) else 1.0 for c in counts]
        weights = [w * (float(sc.get("red_weight", 1)) if s.severity == "stop" else 1.0)
                   for w, s in zip(weights, catalog)]
        print(f"synth: class draw weights (rare < {sc['rare_below']} real boxes x{sc['rare_weight']}, "
              f"stop x{sc.get('red_weight', 1)}): {weights}")
    out = HERE / cfg["paths"]["data"] / sc["out"]
    if out.exists():
        shutil.rmtree(out)
    n = int(count if count is not None else sc["count"])
    t0 = time.time()
    info = generate(out, n, seed=int(cfg["seed"]), catalog=catalog, photos=photos, class_weights=weights,
                    workers=int(workers if workers is not None else sc["workers"]), photo_prob=float(sc["photo_prob"]),
                    tile_prob=float(sc.get("tile_prob", 0.0)), closeup_prob=float(sc.get("closeup_prob", 0.0)))
    dt = time.time() - t0
    samples = info.pop("samples")
    runs = HERE / cfg["paths"]["runs"] / "synth"
    runs.mkdir(parents=True, exist_ok=True)
    overview_sheet(samples[:24], runs / "contact.jpg", names)
    contact_sheet(samples, 200, runs / "crops.png", names, seed=int(cfg["seed"]))
    info["seconds"] = round(dt, 1)
    info["images_per_sec"] = round(n / dt, 2)
    (runs / "stats.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"synth: wrote {n} images, {info['boxes']} boxes to {out} in {dt:.0f}s "
          f"({info['images_per_sec']} img/s); sheets in {runs}")
    return 0


def step_augment(cfg: dict, source: str, workers: int | None, limit: int | None = None) -> int:
    """Camera-realism copies of the *train* split -> data/v1-aug and data/v1-synth-aug (train only).
    Source datasets are read, never modified; val/test are never read."""
    import json
    import time

    from wl.augment import augment_dataset
    from wl.catalog import class_index, load_catalog
    from wl.contact import overview_sheet

    ac = cfg["augment"]
    names = list(class_index(load_catalog(HERE / cfg["catalog"]["classes"])))
    data = Path(cfg["paths"]["data"])
    data = data if data.is_absolute() else HERE / data
    runs = Path(cfg["paths"]["runs"])
    runs = runs if runs.is_absolute() else HERE / runs
    rc = {k: v for k, v in ac.items() if k not in ("sets", "workers")}
    todo = [k for k in ("real", "synth") if source in (k, "both")]
    for key in todo:
        src, out = data / ac["sets"][key]["src"], data / ac["sets"][key]["out"]
        if not (src / "labels" / "train" / "annotations.json").exists():
            print(f"augment: {src} has no train split (run the {'intake' if key == 'real' else 'synth'} step first)",
                  file=sys.stderr)
            return 1
        t0 = time.time()
        info = augment_dataset(src, out, rc, seed=int(cfg["seed"]), names=names,
                               workers=int(workers if workers is not None else ac.get("workers", 3)), limit=limit)
        samples = info.pop("samples")
        sheet = runs / "augment"
        sheet.mkdir(parents=True, exist_ok=True)
        overview_sheet(samples[:50], sheet / f"contact_{key}.jpg", names)
        info["seconds"] = round(time.time() - t0, 1)
        (sheet / f"stats_{key}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"augment: {src.name} -> {out}: " + str({k: v for k, v in info.items() if k != "per_class"}))
    return 0


def step_testset(cfg: dict, fetch: bool) -> int:
    """testset/ -> data/v1 test split. Fetches missing harvested images (--fetch), removes train/val
    near-duplicates of test images from data/v1 and data/v1-aug (test wins), writes stats."""
    import json

    from wl.catalog import load_catalog
    from wl.harvest import Candidate, download
    from wl.label import load_labels
    from wl.testset import (find_leaks, find_repeats, read_manifest, remove_from_dataset, resolve_images, split_paths,
                            testset_stats, write_test_split)

    catalog = load_catalog(HERE / cfg["catalog"]["classes"])
    ts = HERE / "testset"
    raw = HERE / cfg["paths"]["raw"]
    data = HERE / cfg["paths"]["data"]
    runs = HERE / cfg["paths"]["runs"] / "testset"
    runs.mkdir(parents=True, exist_ok=True)
    rows = read_manifest(ts / "manifest.csv")
    for r in rows:
        load_labels(ts / "labels" / f"{Path(r['file']).stem}.json").validate(catalog)
        dst = raw / r["raw"]
        if fetch and not dst.exists() and not r["source"].startswith("roboflow:"):
            size = download(Candidate(url=r["url"], licence=r["licence"], author=r["author"], title=r["title"]), dst)
            print(f"testset: fetched {r['file']} {size}")
    have = resolve_images(ts, raw)
    if len(have) < len(rows):
        print(f"testset: {len(rows) - len(have)} images missing under raw/ (run with --fetch, or intake for the "
              f"Roboflow ones)", file=sys.stderr)
    v1, aug = data / "v1", data / "v1-aug"
    report: dict = {"leaks": [], "removed": {}}
    if (v1 / "labels" / "train" / "annotations.json").exists():
        others = split_paths(v1, "train") + split_paths(v1, "val")
        if (aug / "labels" / "train" / "annotations.json").exists():
            others += split_paths(aug, "train")
        leaks = find_leaks([str(p) for _, p in have], others, cache=runs / "phash_cache.json")
        drop: dict[str, set] = {"train": set(), "val": set()}
        for t, o, dist in leaks:
            op = Path(o)
            drop[op.parent.name].add(op.name)  # an aug leak drops its v1 original too (same file name)
            report["leaks"].append({"test": Path(t).name, "other": str(op.relative_to(data)), "distance": dist})
        report["removed"]["v1"] = remove_from_dataset(v1, {k: sorted(v) for k, v in drop.items()})
        if (aug / "labels" / "train" / "annotations.json").exists():
            report["removed"]["v1-aug"] = remove_from_dataset(aug, {"train": sorted(drop["train"])})
        print(f"testset: {len(leaks)} near-duplicate pairs; removed {report['removed']} train/val images (test wins)")
    report["repeats"] = [(Path(a).name, Path(b).name, d)
                         for a, b, d in find_repeats([str(p) for _, p in have], cache=runs / "phash_cache.json")]
    if report["repeats"]:
        print(f"testset: same photo twice in testset/ (drop one of each pair): {report['repeats']}", file=sys.stderr)
    report["test_split"] = write_test_split(ts, raw, v1, catalog)
    report["stats"] = testset_stats(ts, catalog)
    (runs / "stats.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    st = report["stats"]
    print(f"testset: {st['photos']} photos, {st['makes']} makes, {st['red_instances']} red instances, "
          f"{st['boxes']} boxes, {st['ignore_regions']} ignore regions -> {v1 / 'labels' / 'test'}")
    return 0


def step_mix(cfg: dict, run: str) -> int:
    """Merge train sets into data/mix/<run>/ for PaddleDetection (one COCO file per run)."""
    from wl.mix import RUNS, build_mix

    data = Path(cfg["paths"]["data"])
    data = data if data.is_absolute() else HERE / data
    if run not in RUNS:
        print(f"mix: --run must be one of {sorted(RUNS)}", file=sys.stderr)
        return 1
    print(f"mix: {run}: {build_mix(data, run)}")
    return 0


EVAL_RUNS = ("real_only", "real_synth", "real_synth_aug", "stage2", "v640", "v640c", "v640d", "v640e", "v640f", "v640g")


def step_train(cfg: dict, run: str, epochs: int | None, smoke: int | None, init: str | None, pd: Path | None,
               workers: int | None) -> int:
    """Train one run with PaddleDetection (GPU box) and write its val/test predictions to runs/<run>/."""
    from wl.train import train_run

    info = train_run(HERE, cfg, run, pd=pd or HERE.parent / "PaddleDetection", epochs=epochs, smoke=smoke,
                     init=init, workers=int(workers or 8))
    print(f"train: {run}: {info['seconds']:.0f}s, weights {info['weights']}")
    return 0


def step_eval(cfg: dict) -> int:
    """Score every trained run's predictions (thresholds from val, scores on test), write metrics, confusion.png
    and worst20.png per run, copy the chosen model to runs/best/, and exit by the acceptance decision."""
    import json
    import math

    from wl.catalog import load_catalog
    from wl.evaluate import confusion_png, score_run, worst_sheet
    from wl.train import copy_best, find_weights

    catalog = load_catalog(HERE / cfg["catalog"]["classes"])
    names = [s.id for s in catalog]
    data = HERE / cfg["paths"]["data"] / "v1"
    runs = HERE / cfg["paths"]["runs"]
    val_gts = json.loads((data / "labels" / "val" / "annotations.json").read_text(encoding="utf-8"))
    test_gts = json.loads((data / "labels" / "test" / "annotations.json").read_text(encoding="utf-8"))
    rows = {}
    for run in EVAL_RUNS:
        pv, pt = runs / run / "pred_val" / "bbox.json", runs / run / "pred_test" / "bbox.json"
        if not (pv.exists() and pt.exists()):
            continue
        r = score_run(json.loads(pv.read_text()), val_gts, json.loads(pt.read_text()), test_gts, catalog)
        confusion_png(r["test"]["confusion"], names, runs / run / "confusion.png", title=f"{run} test")
        worst_sheet(r["test"]["misses"], test_gts, data / "images" / "test", names, runs / run / "worst20.png")
        slim = {k: ({kk: vv for kk, vv in v.items() if kk != "misses"} if isinstance(v, dict) and "misses" in v else v)
                for k, v in r.items()}
        slim["worst20"] = r["test"]["misses"][:20]
        (runs / run / "metrics.json").write_text(json.dumps(slim, indent=1), encoding="utf-8")
        rows[run] = r
    if not rows:
        print("eval: no predictions under runs/<run>/pred_{val,test}/bbox.json (run `run.py train` first)",
              file=sys.stderr)
        return 1
    print(f"{'run':16} {'val mAP50':>9} {'test mAP50':>10} {'red rec full':>12} {'harvested':>9} {'unambig':>8} "
          f"{'red->non':>8} {'pass':>5}")
    for run, r in rows.items():
        t, h, u = r["test"], r["harvested"], r["unambiguous"]
        print(f"{run:16} {r['val']['map50']:9.3f} {t['map50']:10.3f} "
              f"{t['red_recall']:6.3f} {t['red_found']:>2}/{t['red_total']:<3} {h['red_recall']:9.3f} "
              f"{u['red_recall']:8.3f} {t['red_to_nonred']:8d} {str(r['pass']):>5}")

    def key(run):
        r = rows[run]
        nz = lambda x: -1.0 if math.isnan(x) else x  # noqa: E731
        return (r["pass"], nz(r["harvested"]["red_recall"]), -r["test"]["red_to_nonred"],
                nz(r["test"]["red_recall"]), nz(r["test"]["map50"]))

    best = max(rows, key=key)
    summary = {"chosen": best, "pass": rows[best]["pass"], "thresholds": rows[best]["thresholds"],
               "runs": {k: {"val_map50": v["val"]["map50"], "test_map50": v["test"]["map50"],
                            "red_recall": v["test"]["red_recall"], "red_found": v["test"]["red_found"],
                            "red_total": v["test"]["red_total"], "red_to_nonred": v["test"]["red_to_nonred"],
                            "harvested_red_recall": v["harvested"]["red_recall"],
                            "harvested_red": f"{v['harvested']['red_found']}/{v['harvested']['red_total']}",
                            "harvested_red_to_nonred": v["harvested"]["red_to_nonred"],
                            "unambiguous_red_recall": v["unambiguous"]["red_recall"],
                            "unambiguous_red": f"{v['unambiguous']['red_found']}/{v['unambiguous']['red_total']}",
                            "gate_full": v["gate_full"], "gate_harvested_recall": v["gate_harvested_recall"],
                            "pass": v["pass"]} for k, v in rows.items()}}
    w = find_weights(runs / best)
    if w.exists():
        copy_best(w, runs / "best")
        (runs / "best" / "thresholds.json").write_text(json.dumps(rows[best]["thresholds"], indent=1))
        summary["weights"] = str(runs / "best" / "best_model.pdparams")
    (runs / "eval_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"eval: chosen {best}; acceptance {'PASS' if rows[best]['pass'] else 'FAIL'} "
          f"(full gate {rows[best]['gate_full']}, harvested recall >= 0.90 {rows[best]['gate_harvested_recall']})")
    return 0 if rows[best]["pass"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=STEPS)
    ap.add_argument("--config", type=Path, default=HERE / "config.yaml")
    ap.add_argument("--count", type=int, default=None, help="synth: number of images")
    ap.add_argument("--workers", type=int, default=None, help="synth: processes (<= 4); train: dataloader workers")
    ap.add_argument("--fetch-photos", action="store_true", help="synth: download missing background photos")
    ap.add_argument("--source", choices=("real", "synth", "both"), default="both", help="augment: which set")
    ap.add_argument("--limit", type=int, default=None, help="augment: only the first N train images")
    ap.add_argument("--run", default="real_synth_aug", help="mix / train: real_only | real_synth | real_synth_aug | stage2")
    ap.add_argument("--fetch", action="store_true", help="testset: download missing harvested images")
    ap.add_argument("--augment", action="store_true", help="intake / synth: also write the -aug copy afterwards")
    ap.add_argument("--epochs", type=int, default=None, help="train: epochs (default 120)")
    ap.add_argument("--smoke", type=int, default=None, help="train: 1 epoch on N images (throughput check)")
    ap.add_argument("--init", default=None, help="train: start weights (stage 2: the winner's best_model)")
    ap.add_argument("--pd", type=Path, default=None, help="train: PaddleDetection checkout (cloned if missing)")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    seed_everything(int(cfg["seed"]))
    if args.step == "catalog":
        return step_catalog(cfg)
    if args.step == "intake":
        rc = step_intake(cfg)
        return rc or (step_augment(cfg, "real", args.workers) if args.augment else 0)
    if args.step == "synth":
        rc = step_synth(cfg, args.count, args.workers, args.fetch_photos)
        return rc or (step_augment(cfg, "synth", args.workers) if args.augment else 0)
    if args.step == "augment":
        return step_augment(cfg, args.source, args.workers, args.limit)
    if args.step == "mix":
        return step_mix(cfg, args.run)
    if args.step == "testset":
        return step_testset(cfg, args.fetch)
    if args.step == "train":
        return step_train(cfg, args.run, args.epochs, args.smoke, args.init, args.pd, args.workers)
    if args.step == "eval":
        return step_eval(cfg)
    print(f"{args.step}: not implemented yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
