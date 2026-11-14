// The acceptance gate's red numbers (ml/warning-lights/wl/evaluate.py: red_found, red_to_nonred) for one photo,
// so the tester-only dev screen can run the held-out check sets on the phone itself. Same rules: IoU >= 0.5,
// predictions at or above their class threshold; a red GT is found when a same-class prediction is matched to it
// (greedy per class in score order); red_to_nonred when any non-stop prediction sits on it.

import { iou, type Box, type Pred } from "./postprocess";

export type GateGt = { cls: number; bbox: Box; red?: boolean };
export type GateCount = { redTotal: number; redFound: number; redToNonred: number };

export function gatePhoto(preds: Pred[], gts: GateGt[], thr: number[], isStop: (cls: number) => boolean, minIou = 0.5): GateCount {
  const kept = preds.filter((p) => p.score >= thr[p.cls]);
  const matched = new Set<number>();
  const classes = new Set(kept.map((p) => p.cls));
  for (const c of classes) {
    for (const p of kept.filter((q) => q.cls === c).sort((a, b) => b.score - a.score)) {
      let best = -1;
      let bestIou = minIou;
      gts.forEach((g, i) => {
        if (g.cls !== c || matched.has(i)) return;
        const o = iou(p.box, g.bbox);
        if (o >= bestIou) {
          best = i;
          bestIou = o;
        }
      });
      if (best >= 0) matched.add(best);
    }
  }
  const out: GateCount = { redTotal: 0, redFound: 0, redToNonred: 0 };
  gts.forEach((g, i) => {
    const red = g.red ?? isStop(g.cls);
    if (!red) return;
    out.redTotal += 1;
    if (matched.has(i)) out.redFound += 1;
    if (kept.some((p) => !isStop(p.cls) && iou(p.box, g.bbox) >= minIou)) out.redToNonred += 1;
  });
  return out;
}
