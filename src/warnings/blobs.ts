// Colour proposals: where a lit red or orange lamp could be, found without the detector. Mirrors
// ml/warning-lights/wl/proposals.py `red_blobs` pixel for pixel (OpenCV's 8-bit HSV, 31 x 31 box blur with
// reflect-101 borders, rectangular dilate/close, 8-connected components); tests/warnings-blobs.test.ts checks
// it against golden cases from that code.
//
// A lit warning lamp is a small emitter: bright, saturated red to orange, brighter than its surround. The
// detector is run again on a window around each blob so a 20 px lamp fills its input (see postprocess.ts).

import type { Rect } from "./postprocess";

const SHIFT = 12;
const SDIV = Array.from({ length: 256 }, (_, i) => (i ? Math.round((255 << SHIFT) / i) : 0));
const HDIV = Array.from({ length: 256 }, (_, i) => (i ? Math.round((180 << SHIFT) / (6 * i)) : 0));

/** OpenCV COLOR_RGB2HSV for 8-bit: H 0..179, S and V 0..255. */
function hsv(px: ArrayLike<number>, n: number, ch: number) {
  const H = new Uint8Array(n);
  const S = new Uint8Array(n);
  const V = new Uint8Array(n);
  const half = 1 << (SHIFT - 1);
  for (let i = 0; i < n; i++) {
    const r = px[i * ch];
    const g = px[i * ch + 1];
    const b = px[i * ch + 2];
    let v = r > g ? r : g;
    if (b > v) v = b;
    let mn = r < g ? r : g;
    if (b < mn) mn = b;
    const diff = v - mn;
    let h = v === r ? g - b : v === g ? b - r + 2 * diff : r - g + 4 * diff;
    h = (h * HDIV[diff] + half) >> SHIFT;
    if (h < 0) h += 180;
    H[i] = h;
    S[i] = (diff * SDIV[v] + half) >> SHIFT;
    V[i] = v;
  }
  return { H, S, V };
}

const reflect101 = (i: number, n: number) => (n === 1 ? 0 : i < 0 ? -i : i >= n ? 2 * n - 2 - i : i);

/** cv2.blur(V, (k, k)) on uint8 with the default reflect-101 border, rounded. Sliding sums: O(n). */
function boxBlur(src: Uint8Array, w: number, h: number, k: number): Uint8Array {
  const r = k >> 1;
  const rows = new Int32Array(w * h);
  for (let y = 0; y < h; y++) {
    const o = y * w;
    let s = 0;
    for (let d = -r; d <= r; d++) s += src[o + reflect101(d, w)];
    rows[o] = s;
    for (let x = 1; x < w; x++) {
      s += src[o + reflect101(x + r, w)] - src[o + reflect101(x - r - 1, w)];
      rows[o + x] = s;
    }
  }
  const out = new Uint8Array(w * h);
  const area = k * k;
  const col = new Int32Array(w);
  for (let d = -r; d <= r; d++) {
    const o = reflect101(d, h) * w;
    for (let x = 0; x < w; x++) col[x] += rows[o + x];
  }
  for (let y = 0; y < h; y++) {
    if (y > 0) {
      const add = reflect101(y + r, h) * w;
      const sub = reflect101(y - r - 1, h) * w;
      for (let x = 0; x < w; x++) col[x] += rows[add + x] - rows[sub + x];
    }
    const o = y * w;
    for (let x = 0; x < w; x++) out[o + x] = Math.round(col[x] / area);
  }
  return out;
}

/** Max (dilate) or min (erode) over a k x k rectangle of a 0/1 mask; pixels outside the image are ignored
 * (OpenCV default). Separable, with a running count of ones per window. */
function morph(src: Uint8Array, w: number, h: number, k: number, max: boolean): Uint8Array {
  const r = k >> 1;
  const pass = (inp: Uint8Array, len: number, lines: number, stride: number, step: number) => {
    const out = new Uint8Array(w * h);
    for (let l = 0; l < lines; l++) {
      const base = l * stride;
      let ones = 0;
      let cells = 0;
      for (let d = 0; d <= Math.min(r, len - 1); d++) { ones += inp[base + d * step]; cells++; }
      for (let i = 0; i < len; i++) {
        out[base + i * step] = max ? (ones > 0 ? 1 : 0) : (ones === cells ? 1 : 0);
        const add = i + r + 1;
        const sub = i - r;
        if (add < len) { ones += inp[base + add * step]; cells++; }
        if (sub >= 0) { ones -= inp[base + sub * step]; cells--; }
      }
    }
    return out;
  };
  return pass(pass(src, w, h, w, 1), h, w, 1, w);
}

/** Bounding boxes (x, y, w, h) of 8-connected components of non-zero pixels. */
function components(m: Uint8Array, w: number, h: number): [number, number, number, number][] {
  const seen = new Uint8Array(w * h);
  const out: [number, number, number, number][] = [];
  const stack: number[] = [];
  for (let start = 0; start < w * h; start++) {
    if (!m[start] || seen[start]) continue;
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    seen[start] = 1;
    stack.push(start);
    while (stack.length) {
      const i = stack.pop()!;
      const x = i % w;
      const y = (i - x) / w;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      for (let dy = -1; dy <= 1; dy++)
        for (let dx = -1; dx <= 1; dx++) {
          const nx = x + dx;
          const ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          const j = ny * w + nx;
          if (m[j] && !seen[j]) { seen[j] = 1; stack.push(j); }
        }
    }
    out.push([x0, y0, x1 - x0 + 1, y1 - y0 + 1]);
  }
  return out;
}

/**
 * Red/orange lit spots in an RGB(A) image of at most `maxSide` px per side (downscale before calling;
 * the scale factor maps the boxes back). Returns x0, y0, x1, y1 boxes in the given image's pixels.
 */
export function redBlobs(px: ArrayLike<number>, w: number, h: number, channels = 4, minPx = 6, maxFrac = 0.2): Rect[] {
  const n = w * h;
  const { H, S, V } = hsv(px, n, channels);
  const blur = boxBlur(V, w, h, 31);
  let m: Uint8Array = new Uint8Array(n);
  const white = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const red = (H[i] <= 22 || H[i] >= 160) && S[i] >= 90 && V[i] >= 110;
    m[i] = red && V[i] - blur[i] > 25 ? 1 : 0;
    white[i] = S[i] < 90 && V[i] > 200 ? 1 : 0;
  }
  m = morph(m, w, h, 5, true); // 3 x 3 dilate, twice
  const near = morph(m, w, h, 7, true);
  for (let i = 0; i < n; i++) m[i] = m[i] | (white[i] & near[i]);
  m = morph(morph(m, w, h, 5, true), w, h, 5, false); // close 5 x 5
  return maskBlobs(m, w, h, minPx, maxFrac);
}

/** Blob boxes from the final mask (the app computes the mask natively with wl-blobs.onnx; this part stays in JS). */
export function maskBlobs(m: Uint8Array, w: number, h: number, minPx = 6, maxFrac = 0.2): Rect[] {
  return components(m, w, h)
    .filter(([, , bw, bh]) => Math.max(bw, bh) >= minPx && bw * bh <= maxFrac * w * h)
    .map(([x, y, bw, bh]) => [x, y, x + bw, y + bh] as Rect);
}
