// Pure-Swift parts of the warning-light detector: view preparation, red-blob proposals, head decode and NMS.
// Each mirrors a reference that tests already pin to the Python policy (ml/warning-lights/wl):
//   prepareView    <- ml/warning-lights/wl/export.py preprocess (was pixels.ts viewFeeds, removed 2026-11-28) (OpenCV INTER_CUBIC)
//   redBlobs       <- ml/warning-lights/wl/proposals.py red_blobs (OpenCV 8-bit HSV, 31x31 box blur, dilate/close, 8-components)
//   decodeHead/nms <- wl/export.py decode + multiclass_nms (Paddle MultiClassNMS)
// No Apple-only frameworks here, so it can be unit-tested anywhere Swift runs.

import Foundation

/// RGBA8 image, rows packed.
public final class RGBAImage {
  public let width: Int
  public let height: Int
  public var pixels: [UInt8]

  public init(width: Int, height: Int, pixels: [UInt8]) {
    self.width = width
    self.height = height
    self.pixels = pixels
  }
}

// MARK: - View preparation

public enum Prep {
  static let mean: [Float] = [0.485, 0.456, 0.406]
  static let std: [Float] = [0.229, 0.224, 0.225]
  static let pad: Float = 114

  /// ppdet Resize(keep_ratio) rounding: side = int(s * side + 0.5), per-axis scale = new / old.
  public static func resizeScales(_ w: Int, _ h: Int, _ size: Int) -> (Double, Double) {
    let s = min(Double(size) / Double(min(w, h)), Double(size) / Double(max(w, h)))
    return (Double(Int(s * Double(w) + 0.5)) / Double(w), Double(Int(s * Double(h) + 0.5)) / Double(h))
  }

  /// OpenCV INTER_CUBIC taps for one axis: dst i samples src floor(f) - 1 ... + 2, f = (i + 0.5) / scale - 0.5,
  /// A = -0.75, indices clamped inside the view [0, n - 1], then shifted by `off` into photo coordinates; a tap
  /// outside the photo [0, limit) becomes -1 (the fill value).
  static func taps(_ dst: Int, _ scale: Double, _ n: Int, _ off: Int, _ limit: Int) -> (idx: [Int], w: [Float]) {
    let A = -0.75
    var idx = [Int](repeating: 0, count: dst * 4)
    var w = [Float](repeating: 0, count: dst * 4)
    for i in 0..<dst {
      let f = (Double(i) + 0.5) / scale - 0.5
      let b = Int(floor(f))
      let t = f - Double(b)
      // Float32 weights, as the TS / graph references store them
      let c0 = Float(((A * (t + 1) - 5 * A) * (t + 1) + 8 * A) * (t + 1) - 4 * A)
      let c1 = Float(((A + 2) * t - (A + 3)) * t * t + 1)
      let c2 = Float(((A + 2) * (1 - t) - (A + 3)) * (1 - t) * (1 - t) + 1)
      let c3 = 1 - c0 - c1 - c2
      let cs = [c0, c1, c2, c3]
      for k in 0..<4 {
        let v = min(n - 1, max(0, b - 1 + k)) + off
        idx[i * 4 + k] = (v >= 0 && v < limit) ? v : -1
        w[i * 4 + k] = cs[k]
      }
    }
    return (idx, w)
  }

  /// Fills `out` (float32 CHW, size x size, contiguous) with the detector input for one view of `img`:
  /// rect = view in photo pixels (may extend past the photo; outside is `fill`), keep-ratio cubic resize,
  /// round to 8 bits, pad bottom/right with 114, ImageNet normalisation. Returns the per-axis scales.
  @discardableResult
  public static func prepareView(_ img: RGBAImage, rect: [Int], size: Int, fill: UInt8,
                                 out: UnsafeMutablePointer<Float>) -> (sx: Double, sy: Double) {
    let x0 = rect[0], y0 = rect[1], vw = rect[2] - rect[0], vh = rect[3] - rect[1]
    let (sx, sy) = resizeScales(vw, vh, size)
    let rw = Int(sx * Double(vw) + 0.5)
    let rh = Int(sy * Double(vh) + 0.5)
    let tx = taps(rw, sx, vw, x0, img.width)
    let ty = taps(rh, sy, vh, y0, img.height)
    let W = img.width
    let fillF = Float(fill)

    // horizontal pass over each photo row the vertical taps use (-1 = a fill row)
    var rowSlot = [Int: Int]()
    var rows: [Int] = []
    for r in ty.idx where rowSlot[r] == nil {
      rowSlot[r] = rows.count
      rows.append(r)
    }
    var tmp = [Float](repeating: 0, count: rows.count * rw * 3)
    img.pixels.withUnsafeBufferPointer { px in
      tmp.withUnsafeMutableBufferPointer { tb in
        for (slot, r) in rows.enumerated() {
          let o = slot * rw * 3
          if r < 0 {
            for i in 0..<(rw * 3) { tb[o + i] = fillF }
            continue
          }
          let rowBase = r * W * 4
          for u in 0..<rw {
            var a0: Float = 0, a1: Float = 0, a2: Float = 0
            for k in 0..<4 {
              let ix = tx.idx[u * 4 + k]
              let wk = tx.w[u * 4 + k]
              if ix < 0 {
                a0 += fillF * wk; a1 += fillF * wk; a2 += fillF * wk
              } else {
                let p = rowBase + ix * 4
                a0 += Float(px[p]) * wk
                a1 += Float(px[p + 1]) * wk
                a2 += Float(px[p + 2]) * wk
              }
            }
            tb[o + u * 3] = a0
            tb[o + u * 3 + 1] = a1
            tb[o + u * 3 + 2] = a2
          }
        }
      }
    }

    // vertical pass, round to 8 bits, normalise, pad
    let plane = size * size
    var scale = [Float](repeating: 0, count: 3)
    var bias = [Float](repeating: 0, count: 3)
    for c in 0..<3 {
      scale[c] = 1 / (255 * std[c])
      bias[c] = -mean[c] / std[c]
    }
    for c in 0..<3 {
      let padV = pad * scale[c] + bias[c]
      let base = out + c * plane
      for i in 0..<plane { base[i] = padV }
    }
    tmp.withUnsafeBufferPointer { tb in
      for v in 0..<rh {
        let s0 = rowSlot[ty.idx[v * 4]]! * rw * 3
        let s1 = rowSlot[ty.idx[v * 4 + 1]]! * rw * 3
        let s2 = rowSlot[ty.idx[v * 4 + 2]]! * rw * 3
        let s3 = rowSlot[ty.idx[v * 4 + 3]]! * rw * 3
        let w0 = ty.w[v * 4], w1 = ty.w[v * 4 + 1], w2 = ty.w[v * 4 + 2], w3 = ty.w[v * 4 + 3]
        for u in 0..<rw {
          for c in 0..<3 {
            let j = u * 3 + c
            let acc = tb[s0 + j] * w0 + tb[s1 + j] * w1 + tb[s2 + j] * w2 + tb[s3 + j] * w3
            let q = min(255, max(0, acc.rounded(.toNearestOrEven)))
            out[c * plane + v * size + u] = q * scale[c] + bias[c]
          }
        }
      }
    }
    return (sx, sy)
  }
}

// MARK: - Red blobs

public enum Blobs {
  static let shift = 12
  static let sdiv: [Int] = (0..<256).map { $0 == 0 ? 0 : Int((Double(255 << Blobs.shift) / Double($0)).rounded()) }
  static let hdiv: [Int] = (0..<256).map { $0 == 0 ? 0 : Int((Double(180 << Blobs.shift) / Double(6 * $0)).rounded()) }

  /// Boxes [x0, y0, x1, y1] of lit red/orange spots; `img` already at most 1600 px per side.
  public static func redBlobs(_ img: RGBAImage, minPx: Int = 6, maxFrac: Double = 0.2) -> [[Int]] {
    let w = img.width, h = img.height, n = w * h
    var H = [UInt8](repeating: 0, count: n)
    var S = [UInt8](repeating: 0, count: n)
    var V = [UInt8](repeating: 0, count: n)
    let half = 1 << (shift - 1)
    sdiv.withUnsafeBufferPointer { sd in
      hdiv.withUnsafeBufferPointer { hd in
        img.pixels.withUnsafeBufferPointer { px in
          H.withUnsafeMutableBufferPointer { Hp in
            S.withUnsafeMutableBufferPointer { Sp in
              V.withUnsafeMutableBufferPointer { Vp in
                for i in 0..<n {
                  let r = Int(px[i &* 4]), g = Int(px[i &* 4 &+ 1]), b = Int(px[i &* 4 &+ 2])
                  let v = max(r, g, b)
                  let mn = min(r, g, b)
                  let diff = v - mn
                  var hh = v == r ? g - b : (v == g ? b - r + 2 * diff : r - g + 4 * diff)
                  hh = (hh * hd[diff] + half) >> shift
                  if hh < 0 { hh += 180 }
                  Hp[i] = UInt8(truncatingIfNeeded: hh)
                  Sp[i] = UInt8(truncatingIfNeeded: (diff * sd[v] + half) >> shift)
                  Vp[i] = UInt8(truncatingIfNeeded: v)
                }
              }
            }
          }
        }
      }
    }
    let blur = boxBlur(V, w, h, 31)
    var m = [UInt8](repeating: 0, count: n)
    var white = [UInt8](repeating: 0, count: n)
    H.withUnsafeBufferPointer { Hp in
      S.withUnsafeBufferPointer { Sp in
        V.withUnsafeBufferPointer { Vp in
          blur.withUnsafeBufferPointer { Bp in
            m.withUnsafeMutableBufferPointer { Mp in
              white.withUnsafeMutableBufferPointer { Wp in
                for i in 0..<n {
                  let hv = Hp[i], sv = Sp[i], vv = Vp[i]
                  let red = (hv <= 22 || hv >= 160) && sv >= 90 && vv >= 110
                  Mp[i] = red && Int(vv) - Int(Bp[i]) > 25 ? 1 : 0
                  Wp[i] = sv < 90 && vv > 200 ? 1 : 0
                }
              }
            }
          }
        }
      }
    }
    m = morph(m, w, h, 5, true)  // 3 x 3 dilate, twice
    let near = morph(m, w, h, 7, true)
    for i in 0..<n { m[i] = m[i] | (white[i] & near[i]) }
    m = morph(morph(m, w, h, 5, true), w, h, 5, false)  // close 5 x 5
    return components(m, w, h)
      .filter { max($0[2], $0[3]) >= minPx && Double($0[2] * $0[3]) <= maxFrac * Double(n) }
      .map { [$0[0], $0[1], $0[0] + $0[2], $0[1] + $0[3]] }
  }

  static func reflect101(_ i: Int, _ n: Int) -> Int {
    if n == 1 { return 0 }
    if i < 0 { return -i }
    if i >= n { return 2 * n - 2 - i }
    return i
  }

  /// cv2.blur(src, (k, k)) with reflect-101 border, rounded half up (k * k is odd, so never a tie).
  static func boxBlur(_ src: [UInt8], _ w: Int, _ h: Int, _ k: Int) -> [UInt8] {
    let r = k >> 1
    var rows = [Int32](repeating: 0, count: w * h)
    var out = [UInt8](repeating: 0, count: w * h)
    let area2 = 2 * k * k
    src.withUnsafeBufferPointer { sp in
      rows.withUnsafeMutableBufferPointer { rp in
        for y in 0..<h {
          let o = y * w
          var s = 0
          for d in -r...r { s += Int(sp[o + reflect101(d, w)]) }
          rp[o] = Int32(s)
          if w > 1 {
            for x in 1..<w {
              s += Int(sp[o + reflect101(x + r, w)]) - Int(sp[o + reflect101(x - r - 1, w)])
              rp[o + x] = Int32(s)
            }
          }
        }
      }
    }
    var col = [Int](repeating: 0, count: w)
    rows.withUnsafeBufferPointer { rp in
      col.withUnsafeMutableBufferPointer { cp in
        out.withUnsafeMutableBufferPointer { op in
          for d in -r...r {
            let o = reflect101(d, h) * w
            for x in 0..<w { cp[x] += Int(rp[o + x]) }
          }
          for y in 0..<h {
            if y > 0 {
              let add = reflect101(y + r, h) * w
              let sub = reflect101(y - r - 1, h) * w
              for x in 0..<w { cp[x] += Int(rp[add + x]) - Int(rp[sub + x]) }
            }
            let o = y * w
            for x in 0..<w { op[o + x] = UInt8(truncatingIfNeeded: (2 * cp[x] + area2 / 2) / area2) }
          }
        }
      }
    }
    return out
  }

  /// Max (dilate) or min (erode) over k x k of a 0/1 mask, ignoring pixels outside the image.
  static func morph(_ src: [UInt8], _ w: Int, _ h: Int, _ k: Int, _ isMax: Bool) -> [UInt8] {
    let r = k >> 1
    func pass(_ inp: [UInt8], _ len: Int, _ lines: Int, _ stride: Int, _ step: Int) -> [UInt8] {
      var out = [UInt8](repeating: 0, count: w * h)
      inp.withUnsafeBufferPointer { ip in
        out.withUnsafeMutableBufferPointer { op in
          for l in 0..<lines {
            let base = l * stride
            var ones = 0, cells = 0
            for d in 0...min(r, len - 1) { ones += Int(ip[base + d * step]); cells += 1 }
            for i in 0..<len {
              op[base + i * step] = isMax ? (ones > 0 ? 1 : 0) : (ones == cells ? 1 : 0)
              let add = i + r + 1, sub = i - r
              if add < len { ones += Int(ip[base + add * step]); cells += 1 }
              if sub >= 0 { ones -= Int(ip[base + sub * step]); cells -= 1 }
            }
          }
        }
      }
      return out
    }
    return pass(pass(src, w, h, w, 1), h, w, 1, w)
  }

  /// Bounding boxes [x, y, w, h] of 8-connected components of non-zero pixels, in scan order.
  static func components(_ m: [UInt8], _ w: Int, _ h: Int) -> [[Int]] {
    var seen = [UInt8](repeating: 0, count: w * h)
    var out: [[Int]] = []
    var stack: [Int] = []
    for start in 0..<(w * h) where m[start] != 0 && seen[start] == 0 {
      var x0 = w, y0 = h, x1 = -1, y1 = -1
      seen[start] = 1
      stack.append(start)
      while let i = stack.popLast() {
        let x = i % w, y = i / w
        x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
        for dy in -1...1 {
          for dx in -1...1 {
            let nx = x + dx, ny = y + dy
            if nx < 0 || ny < 0 || nx >= w || ny >= h { continue }
            let j = ny * w + nx
            if m[j] != 0 && seen[j] == 0 { seen[j] = 1; stack.append(j) }
          }
        }
      }
      out.append([x0, y0, x1 - x0 + 1, y1 - y0 + 1])
    }
    return out
  }
}

// MARK: - Head decode + NMS

public struct Det {
  public var x0: Float, y0: Float, x1: Float, y1: Float
  public var score: Float
  public var cls: Int
}

/// One stride level of the raw head: scores [C, g, g] (already sqrt(cls * quality)) and DFL logits [32, g, g],
/// read through `score(c, cell)` / `reg(ch, cell)` so any memory layout (Core ML strides, float16) works.
public struct HeadLevel {
  public let stride: Int
  public let grid: Int
  public let score: (Int, Int) -> Float
  public let reg: (Int, Int) -> Float

  public init(stride: Int, grid: Int, score: @escaping (Int, Int) -> Float, reg: @escaping (Int, Int) -> Float) {
    self.stride = stride
    self.grid = grid
    self.score = score
    self.reg = reg
  }
}

public enum Head {
  static let regMax = 7
  static let scoreThreshold: Float = 0.025
  static let nmsTopK = 1000
  static let keepTopK = 100
  static let nmsIou: Float = 0.6

  /// wl/export.py decode + multiclass_nms: boxes in detector-input pixels, best first, at most keepTopK.
  public static func detect(_ levels: [HeadLevel], numClasses: Int) -> [Det] {
    // candidates per class over all levels; a cell's box is decoded once, on first use
    var boxes: [[Float]] = []
    var perClass = [[(score: Float, box: Int)]](repeating: [], count: numClasses)
    for lv in levels {
      let g = lv.grid
      for cell in 0..<(g * g) {
        var boxIdx = -1
        for c in 0..<numClasses {
          let s = lv.score(c, cell)
          if s > scoreThreshold {
            if boxIdx < 0 {
              boxIdx = boxes.count
              boxes.append(decodeBox(lv, cell))
            }
            perClass[c].append((s, boxIdx))
          }
        }
      }
    }
    var kept: [Det] = []
    for c in 0..<numClasses where !perClass[c].isEmpty {
      // stable sort by score descending (Python argsort kind="stable" on -score)
      let order = perClass[c].enumerated().sorted { a, b in
        a.element.score != b.element.score ? a.element.score > b.element.score : a.offset < b.offset
      }.prefix(nmsTopK)
      var keep: [Int] = []
      for e in order {
        let b = boxes[e.element.box]
        if keep.allSatisfy({ iou(boxes[perClass[c][$0].box], b) <= nmsIou }) {
          keep.append(e.offset)
        }
      }
      for i in keep {
        let b = boxes[perClass[c][i].box]
        kept.append(Det(x0: b[0], y0: b[1], x1: b[2], y1: b[3], score: perClass[c][i].score, cls: c))
      }
    }
    // global keep_top_k, score descending, stable over class order (Python list.sort is stable)
    let sorted = kept.enumerated().sorted { a, b in
      a.element.score != b.element.score ? a.element.score > b.element.score : a.offset < b.offset
    }
    return sorted.prefix(keepTopK).map { $0.element }
  }

  static func decodeBox(_ lv: HeadLevel, _ cell: Int) -> [Float] {
    let g = lv.grid
    let ax = Float(cell % g) + 0.5
    let ay = Float(cell / g) + 0.5
    var d = [Float](repeating: 0, count: 4)
    for k in 0..<4 {
      var mx = -Float.infinity
      for j in 0...regMax { mx = max(mx, lv.reg(k * (regMax + 1) + j, cell)) }
      var sum: Float = 0, acc: Float = 0
      for j in 0...regMax {
        let e = exp(lv.reg(k * (regMax + 1) + j, cell) - mx)
        sum += e
        acc += e * Float(j)
      }
      d[k] = acc / sum
    }
    let st = Float(lv.stride)
    return [(ax - d[0]) * st, (ay - d[1]) * st, (ax + d[2]) * st, (ay + d[3]) * st]
  }

  static func iou(_ a: [Float], _ b: [Float]) -> Float {
    let iw = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    let ih = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    let inter = iw * ih
    let u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return u > 0 ? inter / max(u, 1e-12) : 0
  }
}
