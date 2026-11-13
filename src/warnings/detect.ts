// On-device warning-light detector: the frozen reading policy of ml/warning-lights/wl/policy.py.
// Views per model: the photo at each of model.json `sizes`, the photo centred on a 2.5x canvas, and windows
// around red blobs; all fused by mean, then red priority, then per-class thresholds.
//
// The native runtime is required lazily (like src/documents/photos.ts): a binary built before it shipped has no
// native module, and an OTA must not crash that build. `canDetect` lets screens hide the camera path.

import { cropWindows, fuse, redPriority, uncrop, type Pred, type Rect } from "./postprocess";
import { decodeHead } from "./decode";
import { redBlobs } from "./blobs";
import { base64Bytes, viewTensor, type Image, type View } from "./pixels";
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

const MODEL_ASSETS = [require("../../assets/models/wl-d.onnx"), require("../../assets/models/wl-e.onnx")];
// Keyed by Core ML on/off so the dev switch takes effect without a restart; a failed load is dropped so the next try retries.
const sessions = new Map<boolean, Promise<Session[]>>();
function getSessions(coreml: boolean): Promise<Session[]> {
  let p = sessions.get(coreml);
  if (!p) {
    p = loadSessions(coreml);
    sessions.set(coreml, p);
    p.catch(() => sessions.delete(coreml));
  }
  return p;
}

async function loadSessions(coreml: boolean): Promise<Session[]> {
  const rt = ort();
  if (!rt) throw new Error("onnxruntime unavailable");
  const { Asset } = require("expo-asset") as typeof import("expo-asset");
  const opts = coreml ? { executionProviders: [{ name: "coreml" as const }, "cpu" as const] } : undefined;
  return Promise.all(
    MODEL_ASSETS.map(async (m) => {
      const a = await Asset.fromModule(m).downloadAsync();
      return rt.InferenceSession.create(modelPath(a.localUri ?? a.uri), opts);
    }),
  );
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
  const { data, sx, sy } = viewTensor(img, view, size);
  const feeds = { [s.inputNames[0]]: new rt.Tensor("float32", data, [1, 3, size, size]) };
  const out = await s.run(feeds);
  const outs = s.outputNames.map((n) => out[n].data as Float32Array);
  return decodeHead(outs, size, meta.classes.length).map((d) => {
    const x = d.rect[0] / sx + view.rect[0];
    const y = d.rect[1] / sy + view.rect[1];
    return { cls: d.cls, score: d.score, box: [x, y, (d.rect[2] - d.rect[0]) / sx, (d.rect[3] - d.rect[1]) / sy] };
  });
}

/** Every view's predictions in photo pixels, in the Python policy's order (per model: sizes, zoom-out; then crops per model). */
export async function photoViews(img: Image, opts: { coreml?: boolean; timing?: Timing } = {}): Promise<Pred[][]> {
  const t = opts.timing ?? {};
  let t0 = Date.now();
  const lap = (k: string) => {
    const n = Date.now();
    t[k] = (t[k] ?? 0) + n - t0;
    t0 = n;
  };
  const ss = await getSessions(opts.coreml ?? true);
  lap("load");
  const { width: w, height: h } = img;
  const z = meta.zoom_out;
  const W2 = Math.trunc(w * z.factor);
  const H2 = Math.trunc(h * z.factor);
  const ox = Math.trunc((W2 - w) / 2);
  const oy = Math.trunc((H2 - h) / 2);
  const zoom: View = { rect: [-ox, -oy, W2 - ox, H2 - oy], fill: z.fill };
  const blobs = redBlobs(img.rgba, w, h, 4);
  const c = meta.crops;
  const wins = cropWindows(blobs, w, h, c.k, c.min_side, c.max_crops);
  lap("blobs");
  const views: Pred[][] = [];
  for (const s of ss) {
    for (const size of meta.sizes) views.push(await runView(s, img, { rect: [0, 0, w, h] }, size));
    views.push(await runView(s, img, zoom, z.size));
  }
  lap("full views");
  for (const s of ss) {
    const cr: Pred[] = [];
    // runView already returns photo pixels, so uncrop gets a zero offset and only keeps boxes centred on a blob
    for (const win of wins) cr.push(...uncrop(await runView(s, img, { rect: win as Rect }, c.size), [0, 0, 0, 0], blobs));
    views.push(cr);
  }
  lap("crops");
  t.crops_n = wins.length;
  return views;
}

/** All fused predictions before thresholds (for the dev screen and the parity check). */
export async function readPhoto(img: Image, opts: { coreml?: boolean; timing?: Timing } = {}): Promise<Pred[]> {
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
