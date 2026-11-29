// The warning-light test photos (assets/warnings-testset, ~11 MB) ship only in builds bundled with
// WL_TESTSET=1; every other bundle (store builds, OTAs) resolves the folder to an empty stub.
import path from "path";

const root = path.resolve(__dirname, "..");
const realIndex = path.join(root, "assets/warnings-testset/index.ts");
const other = path.join(root, "src/warnings/detect.ts");

/** metro.config.js loaded with WL_TESTSET set as given, then one resolve through its resolver. */
function resolve(name: string, env: string | undefined) {
  const prev = process.env.WL_TESTSET;
  if (env === undefined) delete process.env.WL_TESTSET;
  else process.env.WL_TESTSET = env;
  try {
    let config: { resolver: { resolveRequest?: (ctx: unknown, name: string, platform: string | null) => { type: string; filePath: string } } } | undefined;
    jest.isolateModules(() => {
      config = require("../metro.config.js");
    });
    const filePath = name.includes("warnings-testset") ? realIndex : other;
    const context = { resolveRequest: () => ({ type: "sourceFile", filePath }) };
    return config!.resolver.resolveRequest!(context, name, "ios");
  } finally {
    if (prev === undefined) delete process.env.WL_TESTSET;
    else process.env.WL_TESTSET = prev;
  }
}

test("store bundles get the empty test set", () => {
  expect(resolve("../assets/warnings-testset", undefined).filePath).toMatch(/assets\/warnings-testset-stub\.ts$/);
});

test("WL_TESTSET=1 bundles the photos", () => {
  expect(resolve("../assets/warnings-testset", "1").filePath).toBe(realIndex);
});

test("other modules resolve normally", () => {
  expect(resolve("../src/warnings/detect", undefined)).toEqual({ type: "sourceFile", filePath: other });
});

test("the stub has the real test set's shape, empty", () => {
  const stub = require("../assets/warnings-testset-stub");
  expect(stub.TESTSET.photos).toEqual([]);
  expect(stub.TESTSET_ASSETS).toEqual([]);
});
