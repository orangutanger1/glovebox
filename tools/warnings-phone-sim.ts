/**
 * Runs the app's detector end to end the way the phone does, in Node, to catch on-device-only bugs before an OTA:
 * - no global Buffer (Hermes has none),
 * - expo-asset hands back a percent-encoded file:// URI inside "Application Support" (a space in the path),
 * - the onnxruntime stand-in treats the model path like onnxruntime-react-native's native loader (strips file://,
 *   no percent-decoding, "File doesn't exist" otherwise) and checks the execution-provider option shape,
 * - expo-image-manipulator is stood in for by OpenCV (resize to <= max side, JPEG, base64).
 * Then calls detect() (the user-facing path) and loadImage + readPhoto (the dev screen's path).
 *   npx sucrase-node tools/warnings-phone-sim.ts photo1.jpg [photo2.jpg ...]
 */
import fs from "fs";
import os from "os";
import path from "path";
import { execFileSync } from "child_process";
// eslint-disable-next-line @typescript-eslint/no-require-imports
const Module = require("module");
// eslint-disable-next-line @typescript-eslint/no-require-imports
const NodeBuffer: typeof Buffer = require("buffer").Buffer;

const root = path.resolve(__dirname, "..");
const support = fs.mkdtempSync(path.join(os.tmpdir(), "wl-sim-")) + "/Library/Application Support/.expo-internal";
fs.mkdirSync(support, { recursive: true });

const ortNode = require("onnxruntime-node");
const seenProviders: unknown[] = [];
const ortStub = {
  ...ortNode,
  Tensor: ortNode.Tensor,
  InferenceSession: {
    create: async (p: string, opts?: { executionProviders?: unknown[] }) => {
      if (typeof p !== "string") throw new Error("sim: expected a path string");
      let file = p;
      if (file.startsWith("file:/")) {
        file = file.slice(5);
        if (file.startsWith("//")) file = file.slice(2);
      }
      if (!fs.existsSync(file)) throw new Error(`Load model from ${file} failed. File doesn't exist`);
      const eps = opts?.executionProviders ?? [];
      for (const ep of eps) {
        const name = typeof ep === "string" ? ep : (ep as { name?: unknown }).name;
        if (typeof name !== "string" || !["cpu", "coreml", "xnnpack", "nnapi"].includes(name)) throw new Error(`sim: bad EP ${JSON.stringify(ep)}`);
      }
      seenProviders.push(eps);
      return ortNode.InferenceSession.create(file, { executionProviders: ["cpu"] });
    },
  },
};

const assetStub = {
  Asset: {
    fromModule: (m: string) => ({
      downloadAsync: async () => {
        const dest = path.join(support, path.basename(m));
        fs.copyFileSync(m, dest);
        const uri = "file://" + encodeURI(dest);
        return { localUri: uri, uri };
      },
    }),
  },
};

const imStub = {
  SaveFormat: { JPEG: "jpeg" },
  manipulateAsync: async (uri: string, actions: { resize?: { width: number } }[], opts: { base64?: boolean; compress?: number }) => {
    const width = actions.find((a) => a.resize)?.resize?.width ?? 0;
    const py = `import cv2,sys,base64,json
im=cv2.imread(sys.argv[1]); w=int(sys.argv[2])
if w: im=cv2.resize(im,(w,round(im.shape[0]*w/im.shape[1])),interpolation=cv2.INTER_AREA)
ok,b=cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,int(float(sys.argv[3])*100)])
print(json.dumps({'width':im.shape[1],'height':im.shape[0],'base64':base64.b64encode(b.tobytes()).decode() if sys.argv[4]=='1' else None}))`;
    const out = execFileSync("python3", ["-c", py, uri.replace(/^file:\/\//, ""), String(width), String(opts.compress ?? 1), opts.base64 ? "1" : "0"], { maxBuffer: 1 << 28 });
    return { uri, ...JSON.parse(out.toString()) };
  },
};

const stubs: Record<string, unknown> = {
  "onnxruntime-react-native": ortStub,
  "expo-asset": assetStub,
  "expo-image-manipulator": imStub,
  "expo-modules-core": { requireOptionalNativeModule: () => null },
};
const origResolve = Module._resolveFilename;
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
  const photos = process.argv.slice(2);
  const detect = await import("../src/warnings/detect");
  const meta = require("../src/warnings/model.json");
  // Hermes has no Buffer: remove it after Node's own modules are loaded.
  delete (globalThis as { Buffer?: unknown }).Buffer;
  if (typeof (globalThis as { Buffer?: unknown }).Buffer !== "undefined") throw new Error("sim: Buffer still defined");
  for (const coreml of [true, false]) {
    for (const ph of photos) {
      const uri = "file://" + path.resolve(ph);
      const timing: Record<string, number> = {};
      const img = await detect.loadImage(uri);
      const preds = await detect.readPhoto(img, { coreml, timing });
      const found = preds.filter((p) => p.score >= meta.thresholds[meta.classes[p.cls]]);
      console.log(`[dev coreml=${coreml}] ${path.basename(ph)} ${img.width}x${img.height}`, JSON.stringify(timing));
      console.log("   found:", found.map((p) => `${meta.classes[p.cls]} ${p.score.toFixed(2)}`).join(", ") || "nothing");
    }
  }
  const r = await detect.detect("file://" + path.resolve(photos[0]), { force: true });
  console.log("[detect()]", r.status, r.status === "found" ? r.detections.map((d) => d.symbol).join(",") : "");
  console.log("providers seen:", JSON.stringify(seenProviders));
  void NodeBuffer;
}
main().catch((e) => {
  console.error("SIM FAILED:", e);
  process.exit(1);
});
