// Builds the detector's input tensor for one view of a photo, in the layout the Python reference
// (ml/warning-lights/wl/export.py `preprocess`) produces: keep-ratio resize with ppdet's rounding
// (side = int(s * side + 0.5), per-axis scale), pad bottom/right with 114, RGB, ImageNet mean/std, CHW.
//
// A view is a rectangle of a virtual canvas: the photo itself, the photo centred on a larger canvas filled
// with `fill` (zoom-out view), or a window of the photo (crop view). Resampling ports OpenCV INTER_CUBIC (float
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
function cubicTaps(dst: number, scale: number, n: number): { idx: Int32Array; w: Float32Array } {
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

export function viewTensor(img: Image, view: View, size: number): { data: Float32Array; sx: number; sy: number } {
  const [x0, y0, x1, y1] = view.rect;
  const vw = x1 - x0;
  const vh = y1 - y0;
  const [sx, sy] = resizeScales(vw, vh, size);
  const rw = Math.trunc(sx * vw + 0.5);
  const rh = Math.trunc(sy * vh + 0.5);
  const { mean, std, pad } = meta.preprocess;
  const fill = view.fill ?? pad;
  const { rgba, width: W, height: H } = img;
  const tx = cubicTaps(rw, sx, vw);
  const ty = cubicTaps(rh, sy, vh);
  // view pixel (x, y) -> RGB: the photo where it covers the view, `fill` elsewhere (zoom-out canvas)
  const get = (x: number, y: number, c: number) => {
    const X = x + x0;
    const Y = y + y0;
    return X >= 0 && Y >= 0 && X < W && Y < H ? rgba[(Y * W + X) * 4 + c] : fill;
  };
  // horizontal pass for the view rows the vertical taps use
  const rows = new Int32Array(vh).fill(-1);
  let nr = 0;
  for (let i = 0; i < ty.idx.length; i++) if (rows[ty.idx[i]] < 0) rows[ty.idx[i]] = nr++;
  const tmp = new Float32Array(nr * rw * 3);
  for (let y = 0; y < vh; y++) {
    const r = rows[y];
    if (r < 0) continue;
    for (let u = 0; u < rw; u++) {
      for (let c = 0; c < 3; c++) {
        let acc = 0;
        for (let k = 0; k < 4; k++) acc += get(tx.idx[u * 4 + k], y, c) * tx.w[u * 4 + k];
        tmp[(r * rw + u) * 3 + c] = acc;
      }
    }
  }
  const plane = size * size;
  const data = new Float32Array(3 * plane);
  for (let c = 0; c < 3; c++) {
    const padV = (pad / 255 - mean[c]) / std[c];
    for (let v = 0; v < size; v++) {
      for (let u = 0; u < size; u++) {
        let val = padV;
        if (u < rw && v < rh) {
          let acc = 0;
          for (let k = 0; k < 4; k++) acc += tmp[(rows[ty.idx[v * 4 + k]] * rw + u) * 3 + c] * ty.w[v * 4 + k];
          const q = Math.min(255, Math.max(0, Math.round(acc)));
          val = (q / 255 - mean[c]) / std[c];
        }
        data[c * plane + v * size + u] = val;
      }
    }
  }
  return { data, sx, sy };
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
