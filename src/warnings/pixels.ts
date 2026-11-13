// Describes one view of a photo for the app detector graph, which reproduces the Python reference
// (ml/warning-lights/wl/export.py `preprocess`) natively: keep-ratio resize with ppdet's rounding
// (side = int(s * side + 0.5), per-axis scale), pad bottom/right with 114, RGB, ImageNet mean/std, CHW.
//
// A view is a rectangle of a virtual canvas: the photo itself, the photo centred on a larger canvas filled
// with `fill` (zoom-out view), or a window of the photo (crop view). The taps port OpenCV INTER_CUBIC (float
// accumulation, one rounding to 8 bits; OpenCV uses fixed point, so pixels may differ by 1).

import meta from "./model.json";

export type Image = { rgba: Uint8Array; width: number; height: number };
/** Canvas rect [x0, y0, x1, y1] in photo pixels (may extend past the photo), and the fill outside the photo. */
export type View = { rect: [number, number, number, number]; fill?: number };

export function resizeScales(w: number, h: number, size: number): [number, number] {
  const s = Math.min(size / Math.min(w, h), size / Math.max(w, h));
  return [Math.trunc(s * w + 0.5) / w, Math.trunc(s * h + 0.5) / h];
}

/** OpenCV INTER_CUBIC taps for one axis: dst i samples src floor(f) - 1 .. + 2, f = (i + 0.5) / scale - 0.5,
 * A = -0.75, indices clamped to [0, n - 1] (BORDER_REPLICATE within the view). */
export function cubicTaps(dst: number, scale: number, n: number): { idx: Int32Array; w: Float32Array } {
  const A = -0.75;
  const idx = new Int32Array(dst * 4);
  const w = new Float32Array(dst * 4);
  for (let i = 0; i < dst; i++) {
    const f = (i + 0.5) / scale - 0.5;
    const b = Math.floor(f);
    const t = f - b;
    const c = [
      ((A * (t + 1) - 5 * A) * (t + 1) + 8 * A) * (t + 1) - 4 * A,
      ((A + 2) * t - (A + 3)) * t * t + 1,
      ((A + 2) * (1 - t) - (A + 3)) * (1 - t) * (1 - t) + 1,
      0,
    ];
    c[3] = 1 - c[0] - c[1] - c[2];
    for (let k = 0; k < 4; k++) {
      idx[i * 4 + k] = Math.min(n - 1, Math.max(0, b - 1 + k));
      w[i * 4 + k] = c[k];
    }
  }
  return { idx, w };
}

/** Inputs of the app detector graph (ml/warning-lights/tools/make_app_models.py) for one view: the photo bytes go in
 * whole; these tap tables say which photo columns/rows each output pixel blends (index W / H = the fill column/row,
 * for canvas outside the photo). The resampling and normalisation then run natively in onnxruntime. */
export function viewFeeds(img: Image, view: View, size: number) {
  const [x0, y0, x1, y1] = view.rect;
  const vw = x1 - x0;
  const vh = y1 - y0;
  const [sx, sy] = resizeScales(vw, vh, size);
  const rw = Math.trunc(sx * vw + 0.5);
  const rh = Math.trunc(sy * vh + 0.5);
  const toPhoto = (t: { idx: Int32Array }, off: number, limit: number) => {
    const out = new Int32Array(t.idx.length);
    for (let i = 0; i < out.length; i++) {
      const v = t.idx[i] + off;
      out[i] = v >= 0 && v < limit ? v : limit;
    }
    return out;
  };
  const tx = cubicTaps(rw, sx, vw);
  const ty = cubicTaps(rh, sy, vh);
  return {
    xi: toPhoto(tx, x0, img.width),
    xw: tx.w,
    yi: toPhoto(ty, y0, img.height),
    yw: ty.w,
    rw,
    rh,
    fill: view.fill ?? meta.preprocess.pad,
    sx,
    sy,
  };
}

const B64 = new Int16Array(128).fill(-1);
"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/".split("").forEach((c, i) => (B64[c.charCodeAt(0)] = i));

/** Base64 -> bytes without Node's Buffer (Hermes has none). Skips whitespace, stops at padding. */
export function base64Bytes(s: string): Uint8Array {
  const out = new Uint8Array(Math.floor((s.length * 3) / 4));
  let n = 0;
  let acc = 0;
  let bits = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c === 61) break; // '='
    const v = c < 128 ? B64[c] : -1;
    if (v < 0) continue;
    acc = (acc << 6) | v;
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      out[n++] = (acc >> bits) & 0xff;
    }
  }
  return out.subarray(0, n);
}
