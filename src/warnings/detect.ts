// On-device warning-light detector: the frozen reading policy of ml/warning-lights/wl/policy.py.
// Views per model: the photo at each of model.json `sizes`, the photo centred on a 2.5x canvas, and windows
// around red blobs; all fused by mean, grouped into lamps (every symbol scored at one place), and a lamp is shown
// when its best symbol clears that symbol's threshold. The other symbols on the lamp are its candidates: the
// result card asks the lamp's colour and offers them, so the user confirms what the detector read.
//
// The native runtime is required lazily (like src/documents/photos.ts): a binary built before it shipped has no
// native module, and an OTA must not crash that build. `canDetect` lets screens hide the camera path.

import { cropWindows, fuse, lamps, uncrop, type Lamp, type Pred, type Rect } from "./postprocess";
import { maskBlobs } from "./blobs";
import { base64Bytes, viewFeeds, type Image, type View } from "./pixels";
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

type Ort = typeof import("onnxruntime-react-native");
type Session = import("onnxruntime-react-native").InferenceSession;

let ortMod: Ort | null | undefined;
function ort(): Ort | null {
  if (ortMod === undefined) {
    try {
      ortMod = require("onnxruntime-react-native") as Ort;
    } catch {
      ortMod = null;
    }
  }
  return ortMod;
}

export function canDetect(force = false): boolean {
  return (WARNING_CAMERA || force) && (WlDetector !== null || ort() !== null);
}

// wl.onnx is both detectors behind one input preparation (crop, cubic resize, normalise) with decode + NMS after
// each, and wl-blobs.onnx computes the red-blob mask, so every per-pixel step runs natively; JS only sees <= 100
// boxes per model per view. Built by ml/warning-lights/tools/make_app_models.py.
const MODEL_ASSET = require("../../assets/models/wl.onnx");
const BLOBS_ASSET = require("../../assets/models/wl-blobs.onnx");
/** Output names of wl.onnx, in the Python policy's model order. */
const MODELS = ["d_dets", "e_dets"];
type Sessions = { det: Session; blobs: Session };

// Keyed by options so the dev switches take effect without a restart; a failed load is dropped so the next try retries.
const sessions = new Map<string, Promise<Sessions>>();
function getSessions(coreml: boolean, threads: number): Promise<Sessions> {
  const key = `${coreml}/${threads}`;
  let p = sessions.get(key);
  if (!p) {
    p = loadSessions(coreml, threads);
    sessions.set(key, p);
    p.catch(() => sessions.delete(key));
  }
  return p;
}

async function loadSessions(coreml: boolean, threads: number): Promise<Sessions> {
  const rt = ort();
  if (!rt) throw new Error("onnxruntime unavailable");
  const { Asset } = require("expo-asset") as typeof import("expo-asset");
  const open = async (m: number, ml: boolean) => {
    const a = await Asset.fromModule(m).downloadAsync();
    return rt.InferenceSession.create(modelPath(a.localUri ?? a.uri), {
      // the performance cores; the default (every core) also loads the efficiency cores and slows the whole phone
      intraOpNumThreads: threads,
      graphOptimizationLevel: "all",
      ...(ml ? { executionProviders: [{ name: "coreml" }, "cpu"] } : {}),
    });
  };
  return { det: await open(MODEL_ASSET, coreml), blobs: await open(BLOBS_ASSET, false) };
}

/** expo-asset gives a percent-encoded file:// URI ("Application%20Support"); onnxruntime wants a plain path. */
export function modelPath(uri: string): string {
  return uri.startsWith("file://") ? decodeURIComponent(uri.slice("file://".length)) : uri;
}

/** Photo -> RGBA at most `max` px per side (the Python policy reads photos of at most ~1600 px). */
export async function loadImage(uri: string, max = 1600): Promise<Image> {
  const IM = require("expo-image-manipulator") as typeof import("expo-image-manipulator");
  const jpeg = require("jpeg-js") as typeof import("jpeg-js");
  const probe = await IM.manipulateAsync(uri, [], { format: IM.SaveFormat.JPEG, compress: 1 });
  const scale = Math.min(1, max / Math.max(probe.width, probe.height));
  const actions = scale < 1 ? [{ resize: { width: Math.round(probe.width * scale) } }] : [];
  const r = await IM.manipulateAsync(uri, actions, { format: IM.SaveFormat.JPEG, compress: 0.95, base64: true });
  const raw = jpeg.decode(base64Bytes(r.base64 ?? ""), { useTArray: true, formatAsRGBA: true });
  return { rgba: raw.data as Uint8Array, width: raw.width, height: raw.height };
}

/** One view through both detectors: predictions per model (MODELS order), in photo pixels. */
async function runView(s: Session, img: Image, view: View, size: number): Promise<Pred[][]> {
  const rt = ort()!;
  const f = viewFeeds(img, view, size);
  const out = await s.run({
    rgba: new rt.Tensor("uint8", img.rgba, [img.height, img.width, 4]),
    fill: new rt.Tensor("uint8", Uint8Array.of(f.fill), [1]),
    xi: new rt.Tensor("int32", f.xi, [f.xi.length]),
    xw: new rt.Tensor("float32", f.xw, [f.rw, 4, 1]),
    yi: new rt.Tensor("int32", f.yi, [f.yi.length]),
    yw: new rt.Tensor("float32", f.yw, [f.rh, 4, 1, 1]),
    size: new rt.Tensor("int32", Int32Array.of(size), [1]),
  });
  const { sx, sy } = f;
  return MODELS.map((name) => {
    const d = out[name].data as Float32Array; // [k, 6]: x0, y0, x1, y1 (input px), score, class
    const preds: Pred[] = [];
    for (let i = 0; i + 5 < d.length; i += 6) {
      preds.push({
        cls: d[i + 5],
        score: d[i + 4],
        box: [d[i] / sx + view.rect[0], d[i + 1] / sy + view.rect[1], (d[i + 2] - d[i]) / sx, (d[i + 3] - d[i + 1]) / sy],
      });
    }
    return preds;
  });
}

async function photoBlobs(s: Session, img: Image): Promise<Rect[]> {
  const rt = ort()!;
  const out = await s.run({ rgba: new rt.Tensor("uint8", img.rgba, [img.height, img.width, 4]) });
  return maskBlobs(out[s.outputNames[0]].data as Uint8Array, img.width, img.height);
}

/** The pixels of `r` (inside the photo) as their own image: one native copy per row. */
function subImage(img: Image, r: Rect): Image {
  const [x0, y0, x1, y1] = r;
  const w = x1 - x0;
  const h = y1 - y0;
  const rgba = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    const from = ((y0 + y) * img.width + x0) * 4;
    rgba.set(img.rgba.subarray(from, from + w * 4), y * w * 4);
  }
  return { rgba, width: w, height: h };
}

/** Lets the UI draw (and a cancel land) between native runs. */
const breathe = () => new Promise<void>((r) => setTimeout(r, 0));

export type ReadOpts = {
  coreml?: boolean;
  /** onnxruntime intra-op threads (default 2: the iPhone's performance cores). */
  threads?: number;
  timing?: Timing;
  /** Called after each view: done so far, total. */
  onProgress?: (done: number, total: number) => void;
  /** Set `.cancelled = true` to stop after the current view. */
  signal?: { cancelled: boolean };
};

/** Every view's predictions in photo pixels, in the Python policy's order (per model: sizes, zoom-out; then crops per model). */
export async function photoViews(img: Image, opts: ReadOpts = {}): Promise<Pred[][]> {
  const t = opts.timing ?? {};
  let t0 = Date.now();
  const lap = (k: string) => {
    const n = Date.now();
    t[k] = (t[k] ?? 0) + n - t0;
    t0 = n;
  };
  const ss = await getSessions(opts.coreml ?? false, opts.threads ?? 2);
  lap("load");
  const { width: w, height: h } = img;
  const z = meta.zoom_out;
  const W2 = Math.trunc(w * z.factor);
  const H2 = Math.trunc(h * z.factor);
  const ox = Math.trunc((W2 - w) / 2);
  const oy = Math.trunc((H2 - h) / 2);
  const zoom: View = { rect: [-ox, -oy, W2 - ox, H2 - oy], fill: z.fill };
  const blobs = await photoBlobs(ss.blobs, img);
  const c = meta.crops;
  const wins = cropWindows(blobs, w, h, c.k, c.min_side, c.max_crops);
  lap("blobs");
  const total = meta.sizes.length + 1 + wins.length;
  let done = 0;
  const step = async () => {
    opts.onProgress?.(++done, total);
    await breathe();
    if (opts.signal?.cancelled) throw new Error("cancelled");
  };
  // Python policy view order: per model, its sizes then zoom-out; then per model, all its crops as one view
  const full: Pred[][][] = MODELS.map(() => []);
  for (const v of [...meta.sizes.map((size) => ({ view: { rect: [0, 0, w, h] } as View, size })), { view: zoom, size: z.size }]) {
    (await runView(ss.det, img, v.view, v.size)).forEach((p, m) => full[m].push(p));
    await step();
  }
  lap("full views");
  const crops: Pred[][] = MODELS.map(() => []);
  for (const win of wins) {
    // only the window's pixels go in (taps never leave a crop view), then uncrop shifts to photo pixels and keeps
    // boxes centred on a blob
    const sub = subImage(img, win as Rect);
    (await runView(ss.det, sub, { rect: [0, 0, sub.width, sub.height] }, c.size)).forEach((p, m) => crops[m].push(...uncrop(p, win as Rect, blobs)));
    await step();
  }
  lap("crops");
  t.crops_n = wins.length;
  return [...full.flat(), ...crops];
}

const fuseViews = (views: Pred[][]): Lamp[] => lamps(fuse(views, undefined, meta.fusion.iou, meta.fusion.min_score), meta.lamps.iou);

/** One prediction per lamp, its best symbol, before thresholds: what a card would name. */
export const lampTops = (ls: Lamp[]): Pred[] => ls.map((l) => ({ cls: l.cands[0].cls, score: l.cands[0].score, box: l.box }));

/** One prediction per lamp before thresholds (for the dev screen and the parity check). */
export async function readPhoto(img: Image, opts: ReadOpts = {}): Promise<Pred[]> {
  const t = opts.timing ?? {};
  const views = await photoViews(img, { ...opts, timing: t });
  const t0 = Date.now();
  const fused = lampTops(fuseViews(views));
  t.fuse = Date.now() - t0;
  return fused;
}

export type Engine = "native" | "ort";
export type UriOpts = ReadOpts & {
  /** "native" (Swift + Core ML, iOS builds with modules/wl-detector) or "ort" (onnxruntime); default native when present. */
  engine?: Engine;
  /** Core ML compute units for the native engine: all | ane | gpu | cpu. */
  units?: string;
  /** Skip inference and return empty views when the photo's short side is under this many pixels. */
  minSide?: number;
};

export function nativeAvailable(): boolean {
  return WlDetector !== null;
}

/** Native engine: the same views and order as photoViews, run by modules/wl-detector (Core ML). */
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
  const native = (opts.engine ?? (nativeAvailable() ? "native" : "ort")) === "native";
  let width: number;
  let height: number;
  let views: Pred[][];
  if (native) {
    if (!nativeAvailable()) throw new Error("native detector not in this build");
    ({ width, height, views } = await photoViewsNative(uri, { ...opts, timing: t }));
  } else {
    const t0 = Date.now();
    const img = await loadImage(uri);
    t.decode = Date.now() - t0;
    ({ width, height } = img);
    if (opts.minSide && Math.min(width, height) < opts.minSide) return { width, height, preds: [], lamps: [] };
    views = await photoViews(img, { ...opts, timing: t });
  }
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
