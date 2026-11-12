// Decodes the warning-light model's raw head outputs (exported without post-processing so one model file serves
// every input size) and applies Paddle's MultiClassNMS. Mirrors ml/warning-lights/wl/export.py `decode` and
// `multiclass_nms`; tests/warnings-decode.test.ts checks it on real model outputs.
//
// Outputs, batch 1, per FPN level (strides from model.json): scores [HW, C] (already sigmoid), then
// regression [HW, 4 x (reg_max + 1)] as a distribution over distances to the left, top, right, bottom edges.

import meta from "./model.json";
import type { Rect } from "./postprocess";

export type RawDet = { cls: number; score: number; rect: Rect };

export function decodeHead(outputs: Float32Array[], size: number, numClasses: number): RawDet[] {
  const { strides, reg_max: regMax, cell_offset: off } = meta.head;
  const bins = regMax + 1;
  const n = strides.length;
  const rects: Rect[] = [];
  const scores: Float32Array[] = [];
  strides.forEach((st, lv) => {
    const g = Math.ceil(size / st);
    const cls = outputs[lv];
    const reg = outputs[n + lv];
    for (let i = 0; i < g * g; i++) {
      const ax = (i % g) + off;
      const ay = Math.floor(i / g) + off;
      const d = [0, 0, 0, 0];
      for (let side = 0; side < 4; side++) {
        const o = i * 4 * bins + side * bins;
        let mx = -Infinity;
        for (let k = 0; k < bins; k++) mx = Math.max(mx, reg[o + k]);
        let sum = 0;
        let acc = 0;
        for (let k = 0; k < bins; k++) {
          const e = Math.exp(reg[o + k] - mx);
          sum += e;
          acc += e * k;
        }
        d[side] = acc / sum;
      }
      rects.push([(ax - d[0]) * st, (ay - d[1]) * st, (ax + d[2]) * st, (ay + d[3]) * st]);
      scores.push(cls.subarray(i * numClasses, (i + 1) * numClasses));
    }
  });
  return multiclassNms(rects, scores, numClasses);
}

function rectIou(a: Rect, b: Rect): number {
  const iw = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]));
  const ih = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const inter = iw * ih;
  const u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter;
  return u > 0 ? inter / u : 0;
}

export function multiclassNms(rects: Rect[], scores: Float32Array[], numClasses: number): RawDet[] {
  const p = meta.nms;
  const out: RawDet[] = [];
  for (let c = 0; c < numClasses; c++) {
    const idx: number[] = [];
    for (let i = 0; i < rects.length; i++) if (scores[i][c] > p.score_threshold) idx.push(i);
    idx.sort((a, b) => scores[b][c] - scores[a][c] || a - b);
    const kept: number[] = [];
    for (const i of idx.slice(0, p.nms_top_k)) {
      if (kept.every((k) => rectIou(rects[i], rects[k]) <= p.nms_threshold)) kept.push(i);
    }
    for (const i of kept) out.push({ cls: c, score: scores[i][c], rect: rects[i] });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, p.keep_top_k);
}
