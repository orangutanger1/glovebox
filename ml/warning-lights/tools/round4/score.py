"""Round 4: score what the user would SEE (cards), not per-class mAP.

A card is one result on the result screen: a box and the symbol it names. Each card on a labelled lamp is
`right` (names the lamp's class) or `wrong` (names another symbol: the failure the user reported); a card on no
lamp is a `false alarm`; a second card on a lamp already carded is a `duplicate`. Lamps: right / wrong-only /
missed. Red lamps: `red_safe` = some card on it says stop (the old gate's spirit).

Policies:
  base    the shipped app: fuse -> red_priority -> per-class thresholds -> one card per symbol (best box)
  lamp    fuse -> group every class's boxes into lamps -> a lamp shows its top class if that clears its threshold
          (no red_priority); `alts` = other classes on the lamp with >= ALT_RATIO of the top score
  lamp+c  lamp, then the user answers the lamp's colour (simulated from the label): candidates whose catalog
          colours include it are kept, the top one is shown; none left -> the lamp shows nothing ("pick it")

Usage: python -I tools/round4/score.py views.pkl [policy ...]
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wl.catalog import load_catalog
from wl.fusion import fuse, _iou
from wl.postprocess import red_priority

ROOT = Path(__file__).resolve().parents[2]
CAT = load_catalog(ROOT / "classes.yaml")
META = json.loads((ROOT.parents[1] / "src/warnings/model.json").read_text())
NAMES = META["classes"]
TH = [META["thresholds"][n] for n in NAMES]
STOP = {i for i, s in enumerate(CAT) if s.severity == "stop"}


def colour_ok(cid: int, colour: str) -> bool:
    cs = CAT[cid].colours
    return colour in cs or (colour == "amber" and "amber" in cs)


def severity(cid: int, colour: str | None) -> str:
    s = CAT[cid]
    if s.colour_decides:
        if colour == "red":
            return "stop"
        if colour == "amber":
            return "soon"
        return "stop" if "red" in s.colours else "soon"
    return s.severity


def fused(views, iid, cfg):
    vs = [[{**p, "image_id": iid} for p in v] for v in views]
    return fuse(vs, iou=cfg.get("fuse_iou", 0.55), min_score=0.05)


def lamps(preds, iou=0.3):
    """Group fused predictions of every class into lamps (greedy by score, IoU >= iou to the lamp's best box)."""
    out = []
    for p in sorted(preds, key=lambda q: -q["score"]):
        for L in out:
            if _iou(p["bbox"], L["box"]) >= iou:
                L["c"].setdefault(p["category_id"], p["score"])
                break
        else:
            out.append({"box": p["bbox"], "c": {p["category_id"]: p["score"]}})
    return out


def cards_base(views, iid, cfg, colour_of=None):
    ps = red_priority(fused(views, iid, cfg), CAT)
    ps = [p for p in ps if p["score"] >= TH[p["category_id"]]]
    best = {}
    for p in ps:
        if p["category_id"] not in best or best[p["category_id"]]["score"] < p["score"]:
            best[p["category_id"]] = p
    return [{"box": p["bbox"], "cid": p["category_id"], "score": p["score"], "colour": None} for p in best.values()]


def cards_lamp(views, iid, cfg, colour_of=None):
    th_scale = cfg.get("th_scale", 1.0)
    min_side = cfg.get("min_side", 0)
    margin = cfg.get("margin", 0.0)
    out = []
    for L in lamps(fused(views, iid, cfg), cfg.get("lamp_iou", 0.3)):
        if min(L["box"][2], L["box"][3]) < min_side:
            continue
        cands = sorted(L["c"].items(), key=lambda t: -t[1])
        top, s = cands[0]
        if s < TH[top] * th_scale:
            continue
        colour = None
        if colour_of is not None:
            colour = colour_of(L["box"])
            if colour:
                cands = [c for c in cands if colour_ok(c[0], colour)]
                if not cands:
                    continue
                top, s2 = cands[0]
                if s2 < cfg.get("colour_floor", 0.05):
                    continue
        if margin and len(cands) > 1 and cands[1][1] >= (1 - margin) * cands[0][1]:
            # ambiguous: the card shows both; count it as right if either is right (user chooses)
            out.append({"box": L["box"], "cid": top, "alt": cands[1][0], "score": s, "colour": colour})
            continue
        out.append({"box": L["box"], "cid": top, "score": s, "colour": colour})
    return out


def match(box, anns, ign, iou=0.3):
    best, bi = None, iou
    for a in anns:
        v = _iou(box, a["bbox"])
        if v >= bi:
            best, bi = a, v
    if best is None:
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        for a in anns:
            x, y, w, h = a["bbox"]
            if x <= cx <= x + w and y <= cy <= y + h:
                return a, False
        for r in ign:
            x, y, w, h = r["bbox"]
            if x <= cx <= x + w and y <= cy <= y + h:
                return None, True
    return best, False


def score(data, policy, cfg, only=None, use_colour=False, full_labels=True):
    t = dict(cards=0, right=0, wrong=0, false=0, dup=0, ign=0, lamps=0, lamp_right=0, lamp_wrong=0, missed=0,
             red=0, red_safe=0, red_right=0, wrong_up=0, wrong_down=0, ambiguous=0, photos=0)
    wrong_pairs = {}
    gts = data["gts"]
    anns_by = {}
    for a in gts["annotations"]:
        anns_by.setdefault(a["image_id"], []).append(a)
    ign_by = {}
    for r in gts.get("ignore_regions", []):
        ign_by.setdefault(r["image_id"], []).append(r)
    for im in gts["images"]:
        iid = im["id"]
        if only and iid not in only:
            continue
        t["photos"] += 1
        anns, ign = anns_by.get(iid, []), ign_by.get(iid, [])

        def colour_of(box):
            a, _ = match(box, anns, ign)
            return a["colour"] if a else None  # unlabelled lamp: the user's answer is unknown; keep all

        cards = policy(data["views"][iid], iid, cfg, colour_of if use_colour else None)
        seen = {}
        for c in cards:
            t["cards"] += 1
            a, ignored = match(c["box"], anns, ign)
            if a is None:
                if ignored:
                    t["ign"] += 1
                elif full_labels:
                    t["false"] += 1
                continue
            k = a["id"]
            ok = c["cid"] == a["category_id"] or c.get("alt") == a["category_id"]
            if c.get("alt") is not None:
                t["ambiguous"] += 1
            if k in seen:
                t["dup"] += 1
                seen[k].append(ok)
                if not ok:
                    t["wrong"] += 1
                    wrong_pairs[(NAMES[a["category_id"]], NAMES[c["cid"]])] = wrong_pairs.get((NAMES[a["category_id"]], NAMES[c["cid"]]), 0) + 1
                continue
            seen[k] = [ok]
            if ok:
                t["right"] += 1
            else:
                t["wrong"] += 1
                wrong_pairs[(NAMES[a["category_id"]], NAMES[c["cid"]])] = wrong_pairs.get((NAMES[a["category_id"]], NAMES[c["cid"]]), 0) + 1
                gsev = severity(a["category_id"], a["colour"])
                csev = severity(c["cid"], c["colour"])
                order = {"info": 0, "soon": 1, "stop": 2}
                if order[csev] > order[gsev]:
                    t["wrong_up"] += 1
                elif order[csev] < order[gsev]:
                    t["wrong_down"] += 1
        for a in anns:
            if not full_labels and not a.get("red"):
                pass
            t["lamps"] += 1
            got = seen.get(a["id"])
            if got is None:
                t["missed"] += 1
            elif any(got):
                t["lamp_right"] += 1
            else:
                t["lamp_wrong"] += 1
            if a.get("red"):
                t["red"] += 1
                if got and any(got):
                    t["red_right"] += 1
                cs = [c for c in cards if match(c["box"], anns, ign)[0] is a]
                if any(severity(c["cid"], c["colour"]) == "stop" for c in cs):
                    t["red_safe"] += 1
    return t, wrong_pairs


POLICIES = {"base": (cards_base, {}, False), "lamp": (cards_lamp, {}, False), "lamp+c": (cards_lamp, {}, True)}


def report(path, names=None, cfg_over=None):
    D = pickle.load(open(path, "rb"))
    for pn in names or POLICIES:
        fn, cfg, col = POLICIES[pn]
        cfg = {**cfg, **(cfg_over or {})}
        for sn, data in D.items():
            sub = None
            if sn == "test":
                sub = {i["id"] for i in data["gts"]["images"] if not i["file_name"].startswith("rf-")}
            t, wp = score(data, fn, cfg, only=sub, use_colour=col, full_labels=(sn == "test"))
            top = sorted(wp.items(), key=lambda kv: -kv[1])[:6]
            print(f"{pn:7s} {sn:6s} photos {t['photos']:3d} cards {t['cards']:3d} right {t['right']:3d} WRONG {t['wrong']:3d} "
                  f"(up {t['wrong_up']} down {t['wrong_down']}) false {t['false']:3d} dup {t['dup']:3d} amb {t['ambiguous']} | "
                  f"lamps {t['lamps']} right {t['lamp_right']} wrong-only {t['lamp_wrong']} missed {t['missed']} | "
                  f"red {t['red']} safe {t['red_safe']} right {t['red_right']}")
            if top:
                print("         wrong:", ", ".join(f"{g}->{c} {n}" for (g, c), n in top))


if __name__ == "__main__":
    report(sys.argv[1], sys.argv[2:] or None)
