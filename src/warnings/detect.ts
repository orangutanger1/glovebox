// On-device warning-light detector: the frozen reading policy of ml/warning-lights/wl/policy.py.
// Views per model: the photo at each of model.json `sizes`, the photo centred on a 2.5x canvas, and windows
// around red blobs; all fused by mean, grouped into lamps (every symbol scored at one place), and a lamp is shown
// when its best symbol clears that symbol's threshold. The other symbols on the lamp are its candidates: the
// result card asks the lamp's colour and offers them, so the user confirms what the detector read.
//
// Runs on Core ML through modules/wl-detector (Swift: view preparation, red blobs, decode, NMS). The module is
// optional (requireOptionalNativeModule): without it there is no detector and `canDetect` lets screens hide the
// camera path.

import { cropWindows, fuse, lamps, uncrop, type Lamp, type Pred, type Rect } from "./postprocess";
import { WARNING_CAMERA, WARNING_WARMUP_TESTING } from "./flag";
import { WlDetector, type NativeView, type NativeViewResult } from "../../modules/wl-detector";
import meta from "./model.json";

/** `cands`: every symbol scored on this lamp, best first (the first is `symbol`), for the colour check and the
 * "or is it…" choices. */
export type Detection = { symbol: string; score: number; box: [number, number, number, number]; cands: { symbol: string; score: number }[] };
/** `width`/`height`: the photo as read (pixels), so a screen can crop a detection square from it. */
export type DetectResult =
  | { status: "found"; detections: Detection[]; width: number; height: number }
  | { status: "unsure" }
  /** The photo is too small to read lamps from (a thumbnail or a screenshot of one). */
  | { status: "small" }
  | { status: "unavailable" };

/** Photos whose short side is under this many pixels are not read: lamps in them are a few pixels across and
 * the detector's guesses there are noise (a 236x157 web thumbnail gave five confident wrong cards). */
export const MIN_PHOTO_SIDE = 400;
export type Timing = Record<string, number>;

export function canDetect(force = false): boolean {
  return (WARNING_CAMERA || force) && WlDetector !== null;
}

/** Detector output order from the native module, in the Python policy's model order. */
const MODELS = ["d_dets", "e_dets"];

/** Lets the UI draw (and a cancel land) between native runs. */
const breathe = () => new Promise<void>((r) => setTimeout(r, 0));

const fuseViews = (views: Pred[][]): Lamp[] => lamps(fuse(views, undefined, meta.fusion.iou, meta.fusion.min_score), meta.lamps.iou);

/** One prediction per lamp, its best symbol, before thresholds: what a card would name. */
export const lampTops = (ls: Lamp[]): Pred[] => ls.map((l) => ({ cls: l.cands[0].cls, score: l.cands[0].score, box: l.box }));

export type UriOpts = {
  /** Core ML compute units: all | ane | gpu | cpu. */
  units?: string;
  /** Skip inference and return empty views when the photo's short side is under this many pixels. */
  minSide?: number;
  timing?: Timing;
  /** Called after each batch of views: done so far, total. */
  onProgress?: (done: number, total: number) => void;
  /** Set `.cancelled = true` to stop after the current batch. */
  signal?: { cancelled: boolean };
};

export function nativeAvailable(): boolean {
  return WlDetector !== null;
}

/** Every view of the Python policy (per model: sizes, zoom-out; then crops), run by modules/wl-detector (Core ML). */
async function photoViewsNative(uri: string, opts: UriOpts): Promise<{ width: number; height: number; views: Pred[][] }> {
  const N = WlDetector!;
  const t = opts.timing ?? {};
  let t0 = Date.now();
  const lap = (k: string) => {
    const n = Date.now();
    t[k] = (t[k] ?? 0) + n - t0;
    t0 = n;
  };
  await N.load(opts.units ?? "all");
  lap("load");
  const ph = await N.open(uri, meta.crops.blob_max_side);
  lap("decode");
  try {
    const { width: w, height: h } = ph;
    if (opts.minSide && Math.min(w, h) < opts.minSide) return { width: w, height: h, views: [] };
    const minScore = meta.fusion.min_score;
    const pad = meta.preprocess.pad;
    const z = meta.zoom_out;
    const W2 = Math.trunc(w * z.factor);
    const H2 = Math.trunc(h * z.factor);
    const ox = Math.trunc((W2 - w) / 2);
    const oy = Math.trunc((H2 - h) / 2);
    const fullViews: NativeView[] = [
      ...meta.sizes.map((size) => ({ rect: [0, 0, w, h] as NativeView["rect"], size, fill: pad, minScore })),
      { rect: [-ox, -oy, W2 - ox, H2 - oy], size: z.size, fill: z.fill, minScore },
    ];
    // The full views do not need the blobs: start them together, so the CPU finds blobs while Core ML runs.
    const t1 = Date.now();
    const blobsDone = N.blobs(ph.handle).then((flat) => {
      t.blobs = Date.now() - t1;
      return flat;
    });
    const fullDone = N.run(ph.handle, fullViews).then((r) => {
      t["full views"] = Date.now() - t1;
      return r;
    });
    const [flat, fullRes] = await Promise.all([blobsDone, fullDone]);
    t0 = Date.now();
    const blobs: Rect[] = [];
    for (let i = 0; i + 3 < flat.length; i += 4) blobs.push([flat[i], flat[i + 1], flat[i + 2], flat[i + 3]]);
    const c = meta.crops;
    const wins = cropWindows(blobs, w, h, c.k, c.min_side, c.max_crops);
    const cropViews: NativeView[] = wins.map((r) => ({ rect: r as NativeView["rect"], size: c.size, fill: pad, minScore }));
    const all = [...fullViews, ...cropViews];
    const toPreds = (v: NativeView, res: NativeViewResult) =>
      res.dets.map((d) => {
        const preds: Pred[] = [];
        for (let i = 0; i + 5 < d.length; i += 6) {
          // binaries before build 52 ignore minScore and send everything >= 0.025
          if (d[i + 4] < minScore) continue;
          preds.push({
            cls: d[i + 5],
            score: d[i + 4],
            box: [d[i] / res.sx + v.rect[0], d[i + 1] / res.sy + v.rect[1], (d[i + 2] - d[i]) / res.sx, (d[i + 3] - d[i + 1]) / res.sy],
          });
        }
        return preds;
      });
    const results: NativeViewResult[] = [...fullRes];
    opts.onProgress?.(results.length, all.length);
    await breathe();
    if (opts.signal?.cancelled) throw new Error("cancelled");
    // crops in chunks: progress, cancel, and the UI gets to draw between native calls
    const CHUNK = 16;
    for (let i = 0; i < cropViews.length; i += CHUNK) {
      results.push(...(await N.run(ph.handle, cropViews.slice(i, i + CHUNK))));
      opts.onProgress?.(results.length, all.length);
      await breathe();
      if (opts.signal?.cancelled) throw new Error("cancelled");
    }
    lap("crops");
    t.crops_n = wins.length;
    const full: Pred[][][] = MODELS.map(() => []);
    fullViews.forEach((v, i) => toPreds(v, results[i]).forEach((p, m) => full[m].push(p)));
    const crops: Pred[][] = MODELS.map(() => []);
    cropViews.forEach((v, i) =>
      toPreds(v, results[fullViews.length + i]).forEach((p, m) => crops[m].push(...uncrop(p, [0, 0, 0, 0], blobs))),
    );
    return { width: w, height: h, views: [...full.flat(), ...crops] };
  } finally {
    N.close(ph.handle);
  }
}

let warming: Promise<void> | null = null;
/**
 * Compile and load the native detectors ahead of the first scan. The first load after an install or update
 * builds the Neural Engine plan (~10 s on an iPhone 13); after that a load takes milliseconds. Safe to call
 * repeatedly and on builds without the module.
 */
export function warmUpDetector(units = "all"): Promise<void> {
  if (!WlDetector) return Promise.resolve();
  if (!warming) {
    warming = WlDetector.load(units).then(
      () => undefined,
      () => {
        warming = null;
      },
    );
  }
  return warming;
}

/** Launch hook: warm up a few seconds in, when the camera path is on (or being tested). */
export function warmUpAtLaunch(delayMs = 4000): void {
  if (!(WARNING_CAMERA || WARNING_WARMUP_TESTING) || !WlDetector) return;
  setTimeout(() => void warmUpDetector(), delayMs);
}

/** Photo file -> lamps and one prediction per lamp (before thresholds), and the photo size they are in. */
export async function readPhotoUri(uri: string, opts: UriOpts = {}): Promise<{ width: number; height: number; preds: Pred[]; lamps: Lamp[] }> {
  const t = opts.timing ?? {};
  if (!WlDetector) throw new Error("native detector not in this build");
  const { width, height, views } = await photoViewsNative(uri, { ...opts, timing: t });
  const t0 = Date.now();
  const ls = views.length ? fuseViews(views) : [];
  t.fuse = Date.now() - t0;
  return { width, height, preds: lampTops(ls), lamps: ls };
}

/** Lamps -> detections: a lamp is shown when its best symbol clears that symbol's threshold. */
export function toDetections(ls: Lamp[], width: number, height: number): Detection[] {
  const th = meta.thresholds as Record<string, number>;
  const name = (cls: number) => meta.classes[cls];
  return ls
    .filter((l) => l.cands[0].score >= th[name(l.cands[0].cls)])
    .map((l) => ({
      symbol: name(l.cands[0].cls),
      score: l.cands[0].score,
      box: [l.box[0] / width, l.box[1] / height, l.box[2] / width, l.box[3] / height] as Detection["box"],
      cands: l.cands.map((c) => ({ symbol: name(c.cls), score: c.score })),
    }));
}

export async function detect(photoUri: string, opts: { force?: boolean; timing?: Timing } = {}): Promise<DetectResult> {
  if (!canDetect(opts.force)) return { status: "unavailable" };
  try {
    const { width, height, lamps: ls } = await readPhotoUri(photoUri, { timing: opts.timing, minSide: MIN_PHOTO_SIDE });
    if (Math.min(width, height) < MIN_PHOTO_SIDE) return { status: "small" };
    const dets = toDetections(ls, width, height);
    return dets.length ? { status: "found", detections: dets, width, height } : { status: "unsure" };
  } catch {
    return { status: "unavailable" };
  }
}
