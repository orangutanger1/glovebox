// Native warning-light detector for iOS: the frozen reading policy's heavy parts in compiled Swift + Core ML
// (Neural Engine), so a photo is read in about a second instead of several (Hermes interprets JS; onnxruntime on
// the CPU alone needs ~3 s for the policy's ~100 detector runs). JS (src/warnings/detect.ts) still orchestrates:
// it picks the views, then fuses what this returns.
//
//   load(units)            compile (once, cached) and load both detectors; units: all | ane | gpu | cpu
//   open(uri, maxSide)     decode a photo (ImageIO, EXIF-upright, at most maxSide px) -> handle
//   blobs(handle)          red-blob boxes [x0, y0, x1, y1, ...] (Swift port of the JS redBlobs, removed 2026-11-28; source of truth ml/warning-lights/wl/proposals.py)
//   run(handle, views)     each view through both detectors: per view {sx, sy, dets: [model][x0,y0,x1,y1,score,cls,...]}
//                          in detector-input pixels (JS maps them back with sx, sy and the view rect)
//   close(handle)
//
// Models: modules/wl-detector/ios/models/wl-{d,e}.mlp (Core ML packages from ml/warning-lights/tools/to_coreml.py,
// named .mlp so the build copies them as plain folders); compiled on first use into Application Support.

import CoreML
import ExpoModulesCore
import Foundation
import ImageIO
import CoreGraphics

struct ViewSpec: Record {
  @Field var rect: [Int] = []
  @Field var size: Int = 640
  @Field var fill: Int = 114
  /// Detections below this score are dropped before they cross into JS (fusion ignores them anyway: it drops
  /// scores under model.json fusion.min_score, and NMS has already run on everything >= 0.025).
  @Field var minScore: Double = 0
}

final class WlEngine {
  static let shared = WlEngine()
  static let modelNames = ["wl-d", "wl-e"]
  static let modelVersion = "wl-3-coreml-1"
  static let numClasses = 40
  static let strides = [8, 16, 32, 64]
  static let batch = 16

  private let lock = NSLock()
  private var models: [MLModel] = []
  private var units = ""
  private var images: [Int: RGBAImage] = [:]
  private var nextHandle = 1

  // MARK: models

  func load(units: String) throws -> Double {
    lock.lock(); defer { lock.unlock() }
    if units == self.units && models.count == WlEngine.modelNames.count { return 0 }
    let t0 = Date()
    let cfg = MLModelConfiguration()
    switch units {
    case "cpu": cfg.computeUnits = .cpuOnly
    case "gpu": cfg.computeUnits = .cpuAndGPU
    case "ane": cfg.computeUnits = .cpuAndNeuralEngine
    default: cfg.computeUnits = .all
    }
    models = try WlEngine.modelNames.map { try MLModel(contentsOf: try compiledURL($0), configuration: cfg) }
    self.units = units
    return Date().timeIntervalSince(t0) * 1000
  }

  private func compiledURL(_ name: String) throws -> URL {
    let fm = FileManager.default
    let support = try fm.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
      .appendingPathComponent("wl-models", isDirectory: true)
    try fm.createDirectory(at: support, withIntermediateDirectories: true)
    let dest = support.appendingPathComponent("\(name)-\(WlEngine.modelVersion).mlmodelc", isDirectory: true)
    if fm.fileExists(atPath: dest.path) { return dest }
    // models compiled under an older modelVersion are dead weight after an upgrade
    for old in (try? fm.contentsOfDirectory(atPath: support.path)) ?? [] where old.hasPrefix("\(name)-") && old != dest.lastPathComponent {
      try? fm.removeItem(at: support.appendingPathComponent(old, isDirectory: true))
    }
    guard let src = Bundle.main.url(forResource: name, withExtension: "mlp")
      ?? Bundle(for: WlEngine.self).url(forResource: name, withExtension: "mlp") else {
      throw WlError("model \(name).mlp is not in the app bundle")
    }
    // compileModel wants the .mlpackage extension
    let pkg = fm.temporaryDirectory.appendingPathComponent("\(name).mlpackage", isDirectory: true)
    try? fm.removeItem(at: pkg)
    try fm.copyItem(at: src, to: pkg)
    let compiled = try MLModel.compileModel(at: pkg)
    try? fm.removeItem(at: dest)
    try fm.moveItem(at: compiled, to: dest)
    try? fm.removeItem(at: pkg)
    return dest
  }

  // MARK: photos

  func open(uri: String, maxSide: Int) throws -> [String: Any] {
    let t0 = Date()
    guard let url = URL(string: uri), let src = CGImageSourceCreateWithURL(url as CFURL, nil) else {
      throw WlError("cannot open \(uri)")
    }
    let opts: [CFString: Any] = [
      kCGImageSourceCreateThumbnailFromImageAlways: true,
      kCGImageSourceCreateThumbnailWithTransform: true,
      kCGImageSourceThumbnailMaxPixelSize: maxSide,
      kCGImageSourceShouldCacheImmediately: true,
    ]
    guard let cg = CGImageSourceCreateThumbnailAtIndex(src, 0, opts as CFDictionary) else {
      throw WlError("cannot decode \(uri)")
    }
    let w = cg.width, h = cg.height
    var px = [UInt8](repeating: 0, count: w * h * 4)
    let ok = px.withUnsafeMutableBytes { buf -> Bool in
      guard let ctx = CGContext(data: buf.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                                space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return false }
      ctx.interpolationQuality = .high
      ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
      return true
    }
    if !ok { throw WlError("cannot draw \(uri)") }
    lock.lock()
    let handle = nextHandle
    nextHandle += 1
    images[handle] = RGBAImage(width: w, height: h, pixels: px)
    lock.unlock()
    return ["handle": handle, "width": w, "height": h, "ms": Date().timeIntervalSince(t0) * 1000]
  }

  func image(_ handle: Int) throws -> RGBAImage {
    lock.lock(); defer { lock.unlock() }
    guard let img = images[handle] else { throw WlError("no photo \(handle)") }
    return img
  }

  func close(_ handle: Int) {
    lock.lock(); images[handle] = nil; lock.unlock()
  }

  // MARK: views

  func run(handle: Int, views: [ViewSpec]) throws -> [[String: Any]] {
    let img = try image(handle)
    lock.lock(); let ms = models; lock.unlock()
    if ms.isEmpty { throw WlError("models not loaded") }
    var results = [[String: Any]](repeating: [:], count: views.count)
    // same-size views go through Core ML together (batched), in chunks to bound memory
    let bySize = Dictionary(grouping: views.indices, by: { views[$0].size })
    for (size, idxs) in bySize {
      var start = 0
      while start < idxs.count {
        let chunk = Array(idxs[start..<min(idxs.count, start + WlEngine.batch)])
        start += chunk.count
        var inputs: [MLFeatureProvider] = []
        var scales: [(Double, Double)] = []
        for i in chunk {
          let arr = try MLMultiArray(shape: [1, 3, NSNumber(value: size), NSNumber(value: size)], dataType: .float32)
          let ptr = arr.dataPointer.bindMemory(to: Float.self, capacity: 3 * size * size)
          let v = views[i]
          scales.append(Prep.prepareView(img, rect: v.rect, size: size, fill: UInt8(clamping: v.fill), out: ptr))
          inputs.append(try MLDictionaryFeatureProvider(dictionary: ["image": MLFeatureValue(multiArray: arr)]))
        }
        let batch = MLArrayBatchProvider(array: inputs)
        var perModel: [[[Double]]] = Array(repeating: [], count: chunk.count)
        for model in ms {
          let out = try model.predictions(from: batch, options: MLPredictionOptions())
          for j in 0..<chunk.count {
            let dets = try decode(out.features(at: j))
            var flat: [Double] = []
            flat.reserveCapacity(dets.count * 6)
            let minS = Float(views[chunk[j]].minScore)
            for d in dets where d.score >= minS { flat += [Double(d.x0), Double(d.y0), Double(d.x1), Double(d.y1), Double(d.score), Double(d.cls)] }
            perModel[j].append(flat)
          }
        }
        for (j, i) in chunk.enumerated() {
          results[i] = ["sx": scales[j].0, "sy": scales[j].1, "dets": perModel[j]]
        }
      }
    }
    return results
  }

  private func decode(_ f: MLFeatureProvider) throws -> [Det] {
    var levels: [HeadLevel] = []
    for (i, st) in WlEngine.strides.enumerated() {
      guard let cls = f.featureValue(for: "cls\(i)")?.multiArrayValue,
            let reg = f.featureValue(for: "reg\(i)")?.multiArrayValue else { throw WlError("missing head output \(i)") }
      let c = try dense(cls), r = try dense(reg)
      guard c.grid == r.grid, c.channels == WlEngine.numClasses, r.channels == 4 * 8 else {
        throw WlError("unexpected head shapes \(cls.shape) \(reg.shape)")
      }
      let g = c.grid, hw = g * g, cv = c.values, rv = r.values
      levels.append(HeadLevel(
        stride: st, grid: g,
        score: { ch, cell in cv[ch * hw + cell] },
        reg: { ch, cell in rv[ch * hw + cell] }))
    }
    return Head.detect(levels, numClasses: WlEngine.numClasses)
  }

  /// A [1, C, g, g] MLMultiArray as dense Float [C * g * g] (channel-major), honouring Core ML's strides (rows
  /// may be padded) and element type (the Neural Engine returns float16).
  private func dense(_ a: MLMultiArray) throws -> (values: [Float], channels: Int, grid: Int) {
    let shape = a.shape.map { $0.intValue }
    let st = a.strides.map { $0.intValue }
    guard shape.count == 4, shape[0] == 1, shape[2] == shape[3] else { throw WlError("unexpected output shape \(shape)") }
    let C = shape[1], g = shape[2]
    var out = [Float](repeating: 0, count: C * g * g)
    func fill<T>(_ type: T.Type, _ conv: (T) -> Float) {
      // highest offset touched + 1 = 1 + sum over dims of (d - 1) * stride
      let span = 1 + zip(shape, st).reduce(0) { $0 + ($1.0 - 1) * $1.1 }
      let p = a.dataPointer.bindMemory(to: T.self, capacity: span)
      var k = 0
      for c in 0..<C {
        for y in 0..<g {
          let row = c * st[1] + y * st[2]
          for x in 0..<g {
            out[k] = conv(p[row + x * st[3]])
            k += 1
          }
        }
      }
    }
    switch a.dataType {
    case .float32: fill(Float.self) { $0 }
    case .double: fill(Double.self) { Float($0) }
    case .float16:
      #if arch(arm64)
      fill(Float16.self) { Float($0) }
      #else
      throw WlError("float16 output on a non-arm64 device")
      #endif
    default: throw WlError("unexpected output type \(a.dataType.rawValue)")
    }
    return (out, C, g)
  }
}

struct WlError: LocalizedError, CustomStringConvertible {
  let description: String
  init(_ d: String) { description = d }
  var errorDescription: String? { description }
}

public class WlDetectorModule: Module {
  public func definition() -> ModuleDefinition {
    Name("WlDetector")

    AsyncFunction("load") { (units: String) -> Double in
      try WlEngine.shared.load(units: units)
    }

    AsyncFunction("open") { (uri: String, maxSide: Int) -> [String: Any] in
      try WlEngine.shared.open(uri: uri, maxSide: maxSide)
    }

    AsyncFunction("blobs") { (handle: Int) -> [Int] in
      let img = try WlEngine.shared.image(handle)
      return Blobs.redBlobs(img).flatMap { $0 }
    }

    AsyncFunction("run") { (handle: Int, views: [ViewSpec]) -> [[String: Any]] in
      try WlEngine.shared.run(handle: handle, views: views)
    }

    Function("close") { (handle: Int) in
      WlEngine.shared.close(handle)
    }
  }
}
