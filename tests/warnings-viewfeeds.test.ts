import { viewFeeds } from "../src/warnings/pixels";
import golden from "./fixtures/warnings-viewfeeds.json";

// Tap tables for the app detector graph, against ml/warning-lights/tools/check_app_models.py (which checks the
// graph against the Python policy's preprocess on real photos).
test.each(golden.map((c) => [`${c.W}x${c.H} ${c.rect.join(",")} @${c.size}`, c] as const))("viewFeeds matches Python: %s", (_n, c) => {
  const img = { rgba: new Uint8Array(0), width: c.W, height: c.H };
  const f = viewFeeds(img, { rect: c.rect as [number, number, number, number], fill: c.fill }, c.size);
  expect(Array.from(f.xi)).toEqual(c.xi);
  expect(Array.from(f.yi)).toEqual(c.yi);
  Array.from(f.xw).forEach((v, i) => expect(v).toBeCloseTo(c.xw[i], 5));
  Array.from(f.yw).forEach((v, i) => expect(v).toBeCloseTo(c.yw[i], 5));
  expect(f.sx).toBeCloseTo(c.sx, 12);
  expect(f.sy).toBeCloseTo(c.sy, 12);
  expect(f.fill).toBe(c.fill);
});
