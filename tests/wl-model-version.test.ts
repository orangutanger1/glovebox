// The app compiles each Core ML model once and caches it under WlEngine.modelVersion
// (modules/wl-detector/ios/WlDetectorModule.swift). New weights with the same modelVersion never reach phones that
// already compiled the old ones (every upgrade). VERSION.json pins the weights' hash to the version: change the
// .mlp files and this test fails until both are updated.
import crypto from "crypto";
import fs from "fs";
import path from "path";

const IOS = path.join(__dirname, "../modules/wl-detector/ios");
const MODELS = path.join(IOS, "models");

function files(dir: string): string[] {
  return fs
    .readdirSync(dir, { withFileTypes: true })
    .flatMap((e) => (e.isDirectory() ? files(path.join(dir, e.name)) : [path.join(dir, e.name)]))
    .sort();
}

function weightsHash(): string {
  const h = crypto.createHash("sha256");
  for (const d of fs.readdirSync(MODELS).filter((n) => n.endsWith(".mlp")).sort()) {
    for (const f of files(path.join(MODELS, d))) {
      h.update(path.relative(MODELS, f));
      h.update(fs.readFileSync(f));
    }
  }
  return h.digest("hex");
}

const pinned = () => JSON.parse(fs.readFileSync(path.join(MODELS, "VERSION.json"), "utf8")) as { modelVersion: string; sha256: string };
const swiftVersion = () => /static let modelVersion = "([^"]+)"/.exec(fs.readFileSync(path.join(IOS, "WlDetectorModule.swift"), "utf8"))![1];

test("VERSION.json pins the current weights", () => {
  expect(pinned().sha256).toBe(weightsHash());
});

test("Swift modelVersion is the pinned one", () => {
  expect(swiftVersion()).toBe(pinned().modelVersion);
});

test("weights in build 53 (1.3.2) used wl-2-coreml-1; these are newer, so the version moved on", () => {
  expect(pinned().modelVersion).not.toBe("wl-2-coreml-1");
});
