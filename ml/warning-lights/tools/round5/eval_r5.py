"""Round 5 evaluation: cache views for a model list and compare against the shipped v640d + v640e baseline
on harvested test (66), check2 (27), check3 (15), and Roboflow icon graphics (43).

Usage:
  python -I tools/round5/eval_r5.py cache <out.pkl> <onnx1> [onnx2 ...]
  python -I tools/round5/eval_r5.py report <views.pkl> [--scale 1.0]
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import cv2
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.round4.score import score, cards_lamp, CAT, NAMES
from wl.export import predict
from wl.proposals import crop_windows, red_blobs, uncrop

META = json.loads((ROOT.parents[1] / "src/warnings/model.json").read_text())
SETS = {"test": ROOT / "data/v1", "check2": ROOT / "data/check2/v1", "check3": ROOT / "data/check3/v1"}


def views_for_sessions(sessions, img):
    m, h, w = META, *img.shape[:2]
    z = m["zoom_out"]
    H, W = int(h * z["factor"]), int(w * z["factor"])
    y0, x0 = (H - h) // 2, (W - w) // 2
    import numpy as np
    canvas = np.full((H, W, 3), z["fill"], np.uint8)
    canvas[y0:y0 + h, x0:x0 + w] = img
    c = m["crops"]
    blobs = red_blobs(img, max_side=c["blob_max_side"])
    wins = crop_windows(blobs, w, h, k=c["k"], min_side=c["min_side"], max_crops=c["max_crops"])
    out = []
    for s in sessions:
        out += [predict(s, img, size) for size in m["sizes"]]
        zo = predict(s, canvas, z["size"])
        out.append([{**p, "bbox": [p["bbox"][0] - x0, p["bbox"][1] - y0, *p["bbox"][2:]]} for p in zo])
    for s in sessions:
        cr = []
        for win in wins:
            local = predict(s, np.ascontiguousarray(img[win[1]:win[3], win[0]:win[2]]), c["size"])
            cr += uncrop(local, win, blobs)
        out.append(cr)
    return out


def cmd_cache(out_path: str, onnx_paths: list[str]):
    sessions = [ort.InferenceSession(str(Path(p))) for p in onnx_paths]
    res = {}
    for name, d in SETS.items():
        gts = json.loads((d / "labels/test/annotations.json").read_text())
        res[name] = {"gts": gts, "views": {}}
        for im in gts["images"]:
            img = cv2.imread(str(d / "images/test" / im["file_name"]))
            res[name]["views"][im["id"]] = views_for_sessions(sessions, img)
        print(f"cached {name}: {len(gts['images'])} images", flush=True)
    pickle.dump(res, open(out_path, "wb"))


def cmd_report(pkl_path: str, scale: float = 1.0):
    D = pickle.load(open(pkl_path, "rb"))
    cfg = {"th_scale": scale} if scale != 1.0 else {}
    for mode, use_col in [("lamp", False), ("lamp+c", True)]:
        print(f"=== {mode} (th_scale={scale}) ===")
        for sn, data in D.items():
            sub = {i["id"] for i in data["gts"]["images"] if not i["file_name"].startswith("rf-")} if sn == "test" else None
            t, wp = score(data, cards_lamp, cfg, only=sub, use_colour=use_col, full_labels=(sn == "test"))
            print(f"  {sn:6s}: right {t['right']:3d} WRONG {t['wrong']:3d} (up {t['wrong_up']} down {t['wrong_down']}) "
                  f"false {t['false']:3d} dup {t['dup']:2d} missed {t['missed']:2d} | red {t['red']} safe {t['red_safe']} right {t['red_right']}")
        # Also RF icon graphics
        data = D["test"]
        rf = {i["id"] for i in data["gts"]["images"] if i["file_name"].startswith("rf-")}
        t, _ = score(data, cards_lamp, cfg, only=rf, use_colour=use_col, full_labels=True)
        print(f"  {'rf-43':6s}: right {t['right']:3d} WRONG {t['wrong']:3d} (up {t['wrong_up']} down {t['wrong_down']}) "
              f"false {t['false']:3d} dup {t['dup']:2d} missed {t['missed']:2d} | red {t['red']} safe {t['red_safe']} right {t['red_right']}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "cache":
        cmd_cache(sys.argv[2], sys.argv[3:])
    elif cmd == "report":
        scale = float(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--scale" else 1.0
        cmd_report(sys.argv[2], scale)
    else:
        raise SystemExit(f"unknown cmd: {cmd}")
