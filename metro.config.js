// Default Expo Metro config, plus:
// - .onnx as a bundled asset (warning-light detector models, src/warnings/detect.ts);
// - assets/warnings-testset (~11 MB of test photos for the dev screen's on-phone gate run) only when the bundle is
//   made with WL_TESTSET=1; store builds and OTAs get assets/warnings-testset-stub.ts, an empty set.
const path = require("path");
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
config.resolver.assetExts.push("onnx");

// Opt-in worker cap. Twelve default workers on an 8 GB WSL host get
// `expo export --clear` (ship ota) OOM-killed (exit 137); METRO_MAX_WORKERS=2
// exports fine. Unset, Metro keeps its default.
if (process.env.METRO_MAX_WORKERS) config.maxWorkers = Number(process.env.METRO_MAX_WORKERS);

const TESTSET = path.join(__dirname, "assets/warnings-testset/index.ts");
const TESTSET_STUB = path.join(__dirname, "assets/warnings-testset-stub.ts");
const withTestSet = process.env.WL_TESTSET === "1";
const upstream = config.resolver.resolveRequest;
config.resolver.resolveRequest = (context, moduleName, platform) => {
  const res = (upstream ?? context.resolveRequest)(context, moduleName, platform);
  if (!withTestSet && res && res.type === "sourceFile" && res.filePath === TESTSET) return { type: "sourceFile", filePath: TESTSET_STUB };
  return res;
};

module.exports = config;
