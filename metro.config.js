// Default Expo Metro config, plus assets/warnings-testset (~11 MB of test photos for the dev screen's on-phone gate
// run) only in a non-production EAS build with WL_TESTSET=1; store builds and OTAs get assets/warnings-testset-stub.ts.
const path = require("path");
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
// Opt-in worker cap. Twelve default workers on an 8 GB WSL host get
// `expo export --clear` (ship ota) OOM-killed (exit 137); METRO_MAX_WORKERS=2
// exports fine. Unset, Metro keeps its default.
if (process.env.METRO_MAX_WORKERS) config.maxWorkers = Number(process.env.METRO_MAX_WORKERS);

// Matched on a normalised suffix, not the exact path, so a symlinked checkout or a case-insensitive disk cannot
// quietly let the photos back in.
const isTestSet = (p) => {
  const n = p.replace(/\\/g, "/").toLowerCase();
  return n.endsWith("/assets/warnings-testset/index.ts") && !n.includes("/node_modules/");
};
const TESTSET_STUB = path.join(__dirname, "assets/warnings-testset-stub.ts");
const withTestSet = process.env.WL_TESTSET === "1";
// Only a non-production EAS cloud build may carry the photos. A local bundle is how `ship ota` / `eas update`
// publish, so a WL_TESTSET left exported after a gate-run session would ship 11 MB to every user.
if (withTestSet && (!process.env.EAS_BUILD_PROFILE || process.env.EAS_BUILD_PROFILE === "production")) {
  throw new Error(
    `WL_TESTSET=1 is only allowed in a non-production EAS build (EAS_BUILD_PROFILE=${process.env.EAS_BUILD_PROFILE ?? "unset"}). Unset it.`,
  );
}
const upstream = config.resolver.resolveRequest;
config.resolver.resolveRequest = (context, moduleName, platform) => {
  const res = (upstream ?? context.resolveRequest)(context, moduleName, platform);
  if (!withTestSet && res && res.type === "sourceFile" && isTestSet(res.filePath)) return { type: "sourceFile", filePath: TESTSET_STUB };
  return res;
};

module.exports = config;
