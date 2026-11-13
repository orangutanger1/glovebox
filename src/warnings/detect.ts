// On-device warning-light detector: the frozen reading policy of ml/warning-lights/wl/policy.py.
// Views per model: the photo at each of model.json `sizes`, the photo centred on a 2.5x canvas, and windows
// around red blobs; all fused by mean, then red priority, then per-class thresholds.
//
// The native runtime is required lazily (like src/documents/photos.ts): a binary built before it shipped has no
// native module, and an OTA must not crash that build. `canDetect` lets screens hide the camera path.

import { cropWindows, fuse, redPriority, uncrop, type Pred, type Rect } from "./postprocess";
import { decodeHead } from "./decode";
import { maskBlobs } from "./blobs";
import { base64Bytes, viewFeeds, type Image, type View } from "./pixels";
import { WARNING_CAMERA } from "./flag";
import meta from "./model.json";

export type Detection = { symbol: string; score: number; box: [number, number, number, number] };
export type DetectResult = { status: "found"; detections: Detection[] } | { status: "unsure" } | { status: "unavailable" };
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
  return (WARNING_CAMERA || force) && ort() !== null;
}

// The detectors carry their own input preparation (crop, cubic resize, normalise) and wl-blobs computes the red-blob
// mask, so every per-pixel step runs natively: built by ml/warning-lights/tools/make_app_models.py.
const MODEL_ASSETS = [require("../../assets/models/wl-d.onnx"), require("../../assets/models/wl-e.onnx")];
const BLOBS_ASSET = require("../../assets/models/wl-blobs.onnx");
type Sessions = { dets: Session[]; blobs: Session };

// Keyed by Core ML on/off so the dev switch takes effect without a restart; a failed load is dropped so the next try retries.
const sessions = new Map<boolean, Promise<Sessions>>();
function getSessions(coreml: boolean): Promise<Sessions> {
  let p = sessions.get(coreml);
  if (!p) {
    p = loadSessions(coreml);
    sessions.set(coreml, p);
    p.catch(() => sessions.delete(coreml));
  }
  return p;
}

async function loadSessions(coreml: boolean): Promise<Sessions> {
  const rt = ort();
  if (!rt) throw new Error("onnxruntime unavailable");
  const { Asset } = require("expo-asset") as typeof import("expo-asset");
  const open = async (m: number, ml: boolean) => {
    const a = await Asset.fromModule(m).downloadAsync();
    return rt.InferenceSession.create(modelPath(a.localUri ?? a.uri), ml ? { executionProviders: [{ name: "coreml" }, "cpu"] } : undefined);
  };
  const dets = [];
  for (const m of MODEL_ASSETS) dets.push(await open(m, coreml));
  return { dets, blobs: await open(BLOBS_ASSET, false) };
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

async function runView(s: Session, img: Image, view: View, size: number): Promise<Pred[]> {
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
  const outs = s.outputNames.map((n) => out[n].data as Float32Array);
  const { sx, sy } = f;
  return decodeHead(outs, size, meta.classes.length).map((d) => {
    const x = d.rect[0] / sx + view.rect[0];
    const y = d.rect[1] / sy + view.rect[1];
    return { cls: d.cls, score: d.score, box: [x, y, (d.rect[2] - d.rect[0]) / sx, (d.rect[3] - d.rect[1]) / sy] };
  });
}

async function photoBlobs(s: Session, img: Image): Promise<Rect[]> {
  const rt = ort()!;
  const out = await s.run({ rgba: new rt.Tensor("uint8", img.rgba, [img.height, img.width, 4]) });
  return maskBlobs(out[s.outputNames[0]].data as Uint8Array, img.width, img.height);
}

/** Lets the UI draw (and a cancel land) between native runs. */
const breathe = () => new Promise<void>((r) => setTimeout(r, 0));

export type ReadOpts = {
  coreml?: boolean;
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
  const ss = await getSessions(opts.coreml ?? false);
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
  const total = ss.dets.length * (meta.sizes.length + 1 + wins.length);
  let done = 0;
  const step = async () => {
    opts.onProgress?.(++done, total);
    await breathe();
    if (opts.signal?.cancelled) throw new Error("cancelled");
  };
  const views: Pred[][] = [];
  for (const s of ss.dets) {
    for (const size of meta.sizes) {
      views.push(await runView(s, img, { rect: [0, 0, w, h] }, size));
      await step();
    }
    views.push(await runView(s, img, zoom, z.size));
    await step();
  }
  lap("full views");
  for (const s of ss.dets) {
    const cr: Pred[] = [];
    // runView already returns photo pixels, so uncrop gets a zero offset and only keeps boxes centred on a blob
    for (const win of wins) {
      cr.push(...uncrop(await runView(s, img, { rect: win as Rect }, c.size), [0, 0, 0, 0], blobs));
      await step();
    }
    views.push(cr);
  }
  lap("crops");
  t.crops_n = wins.length;
  return views;
}

/** All fused predictions before thresholds (for the dev screen and the parity check). */
export async function readPhoto(img: Image, opts: ReadOpts = {}): Promise<Pred[]> {
  const t = opts.timing ?? {};
  const views = await photoViews(img, { ...opts, timing: t });
  const t0 = Date.now();
  const fused = redPriority(fuse(views, undefined, meta.fusion.iou, meta.fusion.min_score), meta.red_priority.iou, meta.red_priority.ratio);
  t.fuse = Date.now() - t0;
  return fused;
}

export async function detect(photoUri: string, opts: { force?: boolean; timing?: Timing } = {}): Promise<DetectResult> {
  if (!canDetect(opts.force)) return { status: "unavailable" };
  try {
    const img = await loadImage(photoUri);
    const th = meta.thresholds as Record<string, number>;
    const dets = (await readPhoto(img, { timing: opts.timing }))
      .filter((p) => p.score >= th[meta.classes[p.cls]])
      .map((p) => ({
        symbol: meta.classes[p.cls],
        score: p.score,
        box: [p.box[0] / img.width, p.box[1] / img.height, p.box[2] / img.width, p.box[3] / img.height] as Detection["box"],
      }));
    return dets.length ? { status: "found", detections: dets } : { status: "unsure" };
  } catch {
    return { status: "unavailable" };
  }
}
