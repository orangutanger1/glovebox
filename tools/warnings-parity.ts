/**
 * End-to-end parity of the app's detector (src/warnings/detect.ts) with the Python policy
 * (ml/warning-lights/wl/policy.py) on a labelled set, in Node: onnxruntime-node stands in for
 * onnxruntime-react-native (same onnxruntime-common API). Writes COCO results for the Python scorer.
 *   npx sucrase-node tools/warnings-parity.ts ml/warning-lights/data/check3/v1 out.json
 */
import fs from "fs";
import path from "path";
// eslint-disable-next-line @typescript-eslint/no-require-imports
const Module = require("module");

const root = path.resolve(__dirname, "..");
const origResolve = Module._resolveFilename;
const stubs: Record<string, unknown> = {
  "onnxruntime-react-native": require("onnxruntime-node"),
  "expo-modules-core": { requireOptionalNativeModule: () => null },
  "expo-asset": { Asset: { fromModule: (m: string) => ({ downloadAsync: async () => ({ localUri: m, uri: m }) }) } },
};
Module._resolveFilename = function (req: string, ...rest: unknown[]) {
  if (req in stubs) return req;
  if (req.endsWith(".onnx")) return path.join(root, "assets/models", path.basename(req));
  return origResolve.call(this, req, ...rest);
};
const origLoad = Module._load;
Module._load = function (req: string, ...rest: unknown[]) {
  if (req in stubs) return stubs[req];
  if (req.endsWith(".onnx")) return path.join(root, "assets/models", path.basename(req));
  return origLoad.call(this, req, ...rest);
};

async function main() {
  const [set, outFile] = process.argv.slice(2);
  const { readPhoto } = await import("../src/warnings/detect");
  const jpeg = require("jpeg-js");
  const g = JSON.parse(fs.readFileSync(path.join(set, "labels/test/annotations.json"), "utf8"));
  const out: unknown[] = [];
  const t0 = Date.now();
  for (const im of g.images) {
    const raw = jpeg.decode(fs.readFileSync(path.join(set, "images/test", im.file_name)), {
      useTArray: true, formatAsRGBA: true, maxMemoryUsageInMB: 1024,
    });
    const timing: Record<string, number> = {};
    const preds = await readPhoto({ rgba: raw.data, width: raw.width, height: raw.height }, { coreml: false, timing });
    for (const p of preds) out.push({ image_id: im.id, category_id: p.cls, bbox: p.box, score: p.score });
    console.log(im.file_name, JSON.stringify(timing));
  }
  fs.writeFileSync(outFile, JSON.stringify(out));
  console.log("photos", g.images.length, "boxes", out.length, "s/photo", ((Date.now() - t0) / 1000 / g.images.length).toFixed(2));
}
main();
