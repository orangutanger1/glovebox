// The phone's gate scorer must give the Python evaluator's numbers (ml/warning-lights/wl/evaluate.py) on the
// same predictions: the float16-emulated policy's reads of check3 (27/27, r2n 0) and check2 (37/38, r2n 0).
import { gatePhoto } from "../src/warnings/gate";
import { SYMBOLS } from "../src/warnings/catalog";
import meta from "../src/warnings/model.json";
import testset from "../assets/warnings-testset/testset.json";
import preds from "./fixtures/warnings-gate-preds.json";

type P = { id: number; cls: number; box: [number, number, number, number]; score: number };
const thr = meta.classes.map((c) => (meta.thresholds as Record<string, number>)[c]);
const stop = (c: number) => SYMBOLS[c].severity === "stop";

test.each([
  ["check3", 27, 27],
  ["check2", 37, 38],
])("%s matches the Python gate", (set, found, total) => {
  const ps = (preds as unknown as Record<string, P[]>)[set];
  let t = 0, f = 0, r2n = 0;
  for (const ph of testset.photos.filter((p) => p.set === set)) {
    const g = gatePhoto(ps.filter((p) => p.id === ph.id), ph.gts as never, thr, stop);
    t += g.redTotal;
    f += g.redFound;
    r2n += g.redToNonred;
  }
  expect([f, t, r2n]).toEqual([found, total, 0]);
});

test("model classes and the catalog agree", () => {
  expect(SYMBOLS.map((s) => s.id)).toEqual(meta.classes);
});
