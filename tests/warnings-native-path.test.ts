// The JS side of the native engine with a fake module: view list and order, the score floor (passed down and
// re-applied for older binaries), photo-pixel mapping, warm-up once.
jest.mock("../assets/models/wl.onnx", () => 1, { virtual: true });
jest.mock("../assets/models/wl-blobs.onnx", () => 2, { virtual: true });
const calls: { fn: string; arg?: unknown }[] = [];
jest.mock("../modules/wl-detector", () => ({
  WlDetector: {
    load: jest.fn(async (u: string) => {
      calls.push({ fn: "load", arg: u });
      return 1;
    }),
    open: jest.fn(async () => ({ handle: 7, width: 800, height: 600, ms: 1 })),
    blobs: jest.fn(async () => [100, 100, 120, 120]),
    run: jest.fn(async (_h: number, views: { rect: number[]; size: number; minScore?: number }[]) => {
      calls.push({ fn: "run", arg: views });
      // per view, per model: one strong box at detector (10..30) and one weak one under the floor
      return views.map(() => ({ sx: 2, sy: 2, dets: [[10, 10, 30, 30, 0.9, 3, 10, 10, 30, 30, 0.03, 4], []] }));
    }),
    close: jest.fn(),
  },
}));
import { readPhotoUri, warmUpDetector } from "../src/warnings/detect";
import meta from "../src/warnings/model.json";

test("native path: views, floor, mapping", async () => {
  const t: Record<string, number> = {};
  const r = await readPhotoUri("file:///x.jpg", { timing: t });
  expect([r.width, r.height]).toEqual([800, 600]);
  const runs = calls.filter((c) => c.fn === "run").map((c) => c.arg as { rect: number[]; size: number; minScore?: number }[]);
  expect(runs[0].map((v) => v.size)).toEqual([...meta.sizes, meta.zoom_out.size]);
  expect(runs[1].every((v) => v.size === meta.crops.size)).toBe(true);
  expect(runs.flat().every((v) => v.minScore === meta.fusion.min_score)).toBe(true);
  // nothing under the floor survives, the strong class does
  expect(r.preds.some((p) => p.cls === 4)).toBe(false);
  expect(r.preds.some((p) => p.cls === 3)).toBe(true);
  expect(t.crops_n).toBe(runs[1].length);
  expect(Object.keys(t)).toEqual(expect.arrayContaining(["load", "decode", "blobs", "full views", "crops", "fuse"]));
});

test("warm-up loads once", async () => {
  calls.length = 0;
  await Promise.all([warmUpDetector(), warmUpDetector()]);
  expect(calls.filter((c) => c.fn === "load")).toEqual([{ fn: "load", arg: "all" }]);
});
