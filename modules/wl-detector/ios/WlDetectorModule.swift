// Native warning-light detector for iOS: the frozen reading policy's heavy parts in compiled Swift + Core ML
// (Neural Engine), so a photo is read in about a second instead of several (Hermes interprets JS; onnxruntime on
// the CPU alone needs ~3 s for the policy's ~100 detector runs). JS (src/warnings/detect.ts) still orchestrates:
// it picks the views, then fuses what this returns.
//
//   load(units)            compile (once, cached) and load both detectors; units: all | ane | gpu | cpu
//   open(uri, maxSide)     decode a photo (ImageIO, EXIF-upright, at most maxSide px) -> handle
//   blobs(handle)          red-blob boxes [x0, y0, x1, y1, ...] (Swift port of src/warnings/blobs.ts)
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
}

final class WlEngine {
  static let shared = WlEngine()
  static let modelNames = ["wl-d", "wl-e"]
  static let modelVersion = "wl-2-coreml-1"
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
          let out = try model.predictions(fromBatch: batch, options: MLPredictionOptions())
          for j in 0..<chunk.count {
            let dets = try decode(out.features(at: j))
            var flat: [Double] = []
            flat.reserveCapacity(dets.count * 6)
            for d in dets { flat += [Double(d.x0), Double(d.y0), Double(d.x1), Double(d.y1), Double(d.score), Double(d.cls)] }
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
    var keepAlive: [[Float]] = []
    for (i, st) in WlEngine.strides.enumerated() {
      guard let cls = f.featureValue(for: "cls\(i)")?.multiArrayValue,
            let reg = f.featureValue(for: "reg\(i)")?.multiArrayValue else { throw WlError("missing head output \(i)") }
      let g = cls.shape[3].intValue
      let c = toFloats(cls), r = toFloats(reg)
      keepAlive.append(c.values); keepAlive.append(r.values)
      let cv = c.values, cs = c.strides, rv = r.values, rs = r.strides
      levels.append(HeadLevel(
        stride: st, grid: g,
        score: { ch, cell in cv[ch * cs[1] + (cell / g) * cs[2] + (cell % g) * cs[3]] },
        reg: { ch, cell in rv[ch * rs[1] + (cell / g) * rs[2] + (cell % g) * rs[3]] }))
    }
    _ = keepAlive
    return Head.detect(levels, numClasses: WlEngine.numClasses)
  }

  /// An MLMultiArray's storage as Float, with its element strides (Core ML may pad rows).
  private func toFloats(_ a: MLMultiArray) -> (values: [Float], strides: [Int]) {
    let strides = a.strides.map { $0.intValue }
    var span = 1
    for (d, s) in zip(a.shape.map { $0.intValue }, strides) { span = max(span, (d - 1) * s + 1) }
    var out = [Float](repeating: 0, count: span)
    switch a.dataType {
    case .float32:
      let p = a.dataPointer.bindMemory(to: Float.self, capacity: span)
      for i in 0..<span { out[i] = p[i] }
    case .double:
      let p = a.dataPointer.bindMemory(to: Double.self, capacity: span)
      for i in 0..<span { out[i] = Float(p[i]) }
    case .float16:
      #if arch(arm64)
      let p = a.dataPointer.bindMemory(to: Float16.self, capacity: span)
      for i in 0..<span { out[i] = Float(p[i]) }
      #endif
    default:
      for i in 0..<min(span, a.count) { out[i] = a[i].floatValue }
    }
    return (out, strides)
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
