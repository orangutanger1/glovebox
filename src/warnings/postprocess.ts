// Post-processing for the warning-light detector. Mirrors the Python code the acceptance gate was measured
// with (ml/warning-lights/wl/fusion.py, wl/postprocess.py, wl/proposals.py); tests/warnings-postprocess.test.ts
// checks it against golden cases generated from that code. Change both together.
//
// One photo is read through several views (two models x input sizes, a zoomed-out copy, and crops around
// bright red blobs). `fuse` votes across views: a lamp's score is the weighted mean of each view's best score,
// a view that saw nothing counting 0. `lamps` then groups every symbol's boxes by place: one lamp, its candidate
// symbols best first. (`redPriority`, which dropped a milder reading under a stop-level one, is no longer used:
// it turned amber check-engine lamps into "battery" cards. The user's colour answer chooses among candidates now.)

import { SYMBOLS } from "./catalog";

/** x, y, w, h in image pixels. */
export type Box = [number, number, number, number];
/** x0, y0, x1, y1 in image pixels. */
export type Rect = [number, number, number, number];
export type Pred = { cls: number; box: Box; score: number };

export function iou(a: Box, b: Box): number {
  const ax1 = a[0] + a[2];
  const ay1 = a[1] + a[3];
  const bx1 = b[0] + b[2];
  const by1 = b[1] + b[3];
  const iw = Math.max(0, Math.min(ax1, bx1) - Math.max(a[0], b[0]));
  const ih = Math.max(0, Math.min(ay1, by1) - Math.max(a[1], b[1]));
  const inter = iw * ih;
  const u = a[2] * a[3] + b[2] * b[3] - inter;
  return u > 0 ? inter / u : 0;
}

export function fuse(views: Pred[][], weights?: number[], minIou = 0.55, minScore = 0.05): Pred[] {
  const w = weights ?? views.map(() => 1);
  const total = w.reduce((s, x) => s + x, 0);
  const byCls = new Map<number, { score: number; view: number; box: Box }[]>();
  views.forEach((ps, v) => {
    for (const p of ps) {
      if (p.score < minScore) continue;
      const g = byCls.get(p.cls) ?? [];
      g.push({ score: p.score, view: v, box: p.box });
      byCls.set(p.cls, g);
    }
  });
  const out: Pred[] = [];
  for (const [cls, ps] of byCls) {
    ps.sort((a, b) => b.score - a.score);
    const clusters: { box: Box; best: Map<number, number> }[] = [];
    for (const p of ps) {
      const c = clusters.find((k) => iou(p.box, k.box) >= minIou);
      if (c) c.best.set(p.view, Math.max(c.best.get(p.view) ?? 0, p.score));
      else clusters.push({ box: p.box, best: new Map([[p.view, p.score]]) });
    }
    for (const c of clusters) {
      let s = 0;
      for (const [v, sc] of c.best) s += sc * w[v];
      out.push({ cls, box: c.box, score: s / total });
    }
  }
  return out;
}

const STOP = new Set(SYMBOLS.flatMap((s, i) => (s.severity === "stop" ? [i] : [])));

export function redPriority(preds: Pred[], minIou = 0.5, ratio = 0.5): Pred[] {
  const reds = preds.filter((p) => STOP.has(p.cls));
  return preds.filter(
    (p) => STOP.has(p.cls) || !reds.some((q) => q.score >= ratio * p.score && iou(p.box, q.box) >= minIou),
  );
}

/** Square-ish windows k x the blob around each blob (largest first); a blob whose centre already sits well inside
 * an earlier window of comparable scale shares it. */
export function cropWindows(blobs: Rect[], width: number, height: number, k = 4, minSide = 48, maxCrops = 80): Rect[] {
  const area = (b: Rect) => (b[2] - b[0]) * (b[3] - b[1]);
  const made: Rect[] = [];
  for (const b of [...blobs].sort((a, c) => area(c) - area(a)).slice(0, maxCrops)) {
    const cx = (b[0] + b[2]) / 2;
    const cy = (b[1] + b[3]) / 2;
    const s = Math.max(b[2] - b[0], b[3] - b[1]);
    const inside = made.some(
      (c) =>
        c[0] + 0.2 * (c[2] - c[0]) <= cx && cx <= c[2] - 0.2 * (c[2] - c[0]) &&
        c[1] + 0.2 * (c[3] - c[1]) <= cy && cy <= c[3] - 0.2 * (c[3] - c[1]) &&
        c[2] - c[0] <= 8 * s,
    );
    if (inside) continue;
    const side = Math.max(k * s, minSide);
    const x0 = Math.trunc(Math.max(0, cx - side / 2));
    const y0 = Math.trunc(Math.max(0, cy - side / 2));
    const x1 = Math.trunc(Math.min(width, cx + side / 2));
    const y1 = Math.trunc(Math.min(height, cy + side / 2));
    if (x1 - x0 >= 8 && y1 - y0 >= 8) made.push([x0, y0, x1, y1]);
  }
  return made;
}

/** Crop-frame predictions -> image frame, keeping only boxes centred on (or just around) a blob. */
export function uncrop(preds: Pred[], window: Rect, blobs: Rect[], pad = 0.25): Pred[] {
  const out: Pred[] = [];
  for (const p of preds) {
    const x = p.box[0] + window[0];
    const y = p.box[1] + window[1];
    const cx = x + p.box[2] / 2;
    const cy = y + p.box[3] / 2;
    const near = blobs.some(
      (b) =>
        b[0] - pad * (b[2] - b[0]) <= cx && cx <= b[2] + pad * (b[2] - b[0]) &&
        b[1] - pad * (b[3] - b[1]) <= cy && cy <= b[3] + pad * (b[3] - b[1]),
    );
    if (near) out.push({ ...p, box: [x, y, p.box[2], p.box[3]] });
  }
  return out;
}

/** One lit lamp: where it is, and every symbol the detector scored there, best first. */
export type Lamp = { box: Box; cands: { cls: number; score: number }[] };

/** Fused predictions of every class -> lamps: greedy by score, a box joins the lamp whose best box it overlaps
 * (IoU >= minIou); a lamp keeps each class's best score. Mirrors wl/postprocess.py `lamps`. */
export function lamps(preds: Pred[], minIou = 0.3): Lamp[] {
  const out: Lamp[] = [];
  for (const p of [...preds].sort((a, b) => b.score - a.score)) {
    const l = out.find((k) => iou(p.box, k.box) >= minIou);
    if (!l) out.push({ box: p.box, cands: [{ cls: p.cls, score: p.score }] });
    else if (!l.cands.some((c) => c.cls === p.cls)) l.cands.push({ cls: p.cls, score: p.score });
  }
  return out;
}
