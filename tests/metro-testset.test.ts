// The warning-light test photos (assets/warnings-testset, ~11 MB) ship only in builds bundled with
// WL_TESTSET=1; every other bundle (store builds, OTAs) resolves the folder to an empty stub.
import path from "path";

const root = path.resolve(__dirname, "..");
const realIndex = path.join(root, "assets/warnings-testset/index.ts");
const other = path.join(root, "src/warnings/detect.ts");

function withEnv<T>(vars: Record<string, string | undefined>, f: () => T): T {
  const prev = Object.fromEntries(Object.keys(vars).map((k) => [k, process.env[k]]));
  const set = (v: Record<string, string | undefined>) => {
    for (const [k, x] of Object.entries(v)) {
      if (x === undefined) delete process.env[k];
      else process.env[k] = x;
    }
  };
  set(vars);
  try {
    return f();
  } finally {
    set(prev);
  }
}

function loadConfig() {
  let config: { resolver: { resolveRequest?: (ctx: unknown, name: string, platform: string | null) => { type: string; filePath: string } } } | undefined;
  jest.isolateModules(() => {
    config = require("../metro.config.js");
  });
  return config!;
}

/** metro.config.js loaded with WL_TESTSET set as given, then one resolve through its resolver. */
function resolve(name: string, env: string | undefined, resolvedTo?: string, profile: string | undefined = env ? "preview" : undefined) {
  return withEnv({ WL_TESTSET: env, EAS_BUILD_PROFILE: profile }, () => {
    const filePath = resolvedTo ?? (name.includes("warnings-testset") ? realIndex : other);
    const context = { resolveRequest: () => ({ type: "sourceFile", filePath }) };
    return loadConfig().resolver.resolveRequest!(context, name, "ios");
  });
}

test("store bundles get the empty test set", () => {
  expect(resolve("../assets/warnings-testset", undefined).filePath).toMatch(/assets\/warnings-testset-stub\.ts$/);
});

test("WL_TESTSET=1 bundles the photos in a non-production EAS build", () => {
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

test("a differently spelled path to the test set still gets the stub (case, symlinked checkout)", () => {
  expect(resolve("../assets/warnings-testset", undefined, realIndex.replace("assets/warnings-testset", "Assets/Warnings-TestSet")).filePath).toMatch(/warnings-testset-stub\.ts$/);
  expect(resolve("../assets/warnings-testset", undefined, "/elsewhere/checkout/assets/warnings-testset/index.ts").filePath).toMatch(/warnings-testset-stub\.ts$/);
});

test("a node_modules package with a similar name is left alone", () => {
  const p = path.join(root, "node_modules/some-pkg/assets/warnings-testset/index.ts");
  expect(resolve("some-pkg", undefined, p).filePath).toBe(p);
});

test("WL_TESTSET=1 outside an EAS build (a local export, so an OTA) refuses to load", () => {
  expect(() => withEnv({ WL_TESTSET: "1", EAS_BUILD_PROFILE: undefined }, loadConfig)).toThrow(/WL_TESTSET/);
});

test("WL_TESTSET=1 in a production EAS build refuses to load", () => {
  expect(() => withEnv({ WL_TESTSET: "1", EAS_BUILD_PROFILE: "production" }, loadConfig)).toThrow(/WL_TESTSET/);
});
