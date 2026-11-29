# App Size Trim Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cut ~30–40 MB from the iOS app (125.6 MB on the store, build 53) by keeping the 11 MB warning-light test photos out of store bundles and removing the onnxruntime fallback engine (9.4 MB of ONNX files + the statically linked library).

**Architecture:** Metro resolves `assets/warnings-testset` to an empty stub unless `WL_TESTSET=1` is set at bundle time, so the dev screen's on-phone gate run still works in a one-off build. The warning-light reader becomes Core ML only (`modules/wl-detector`, already the default engine on every iOS build since 11-13); the JS onnxruntime path, its pixel/blob helpers, its Node parity tools and the `onnxruntime-*` packages go.

**Tech Stack:** Expo 57 / RN 0.86, Metro, Jest, EAS Build.

**Spec:** This conversation (2026-11-28). Measured build 53 `.app`: 116 MiB — binary 45 MB (onnxruntime inside), `assets/warnings-testset` 11 MB, `wl.onnx` 9.4 MB, Frameworks 26 MB, jsbundle 8.3 MB, `.mlp` 5 MB.

## Global Constraints

- Needs a native build (new binary); `runtimeVersion` policy is `appVersion`, so ship as a new app version (1.3.3), never as an OTA to 1.3.2 binaries.
- Do not build, submit or publish anything without the user asking (memory: proceed = next step only).
- Fixes-only release: version goes in `NO_RELEASE` in `src/whatsnew/state.ts` (no What's new screen).
- Detector behaviour on users' phones must not change: native engine, same views, same thresholds.
- Ship log entry in `docs/superpowers/specs/2026-08-26-funnel-comparability-register.md` when it ships.

## Review Focus

1. Build without the native module (tests, a hypothetical broken binary) → `canDetect()` false, warning screen shows the picker only, no crash on import (no `require` of a deleted asset/package left anywhere). Pinned in Task 2.
2. `WL_TESTSET` unset during `eas update` / production `eas build` → no `check2-*.jpg` / `check3-*.jpg` in the bundle. Pinned in Task 1 (unit) and Task 3 (export check).
3. Dev screen opened in a store build → "Run test set" says the set isn't in this build instead of throwing on an empty list (division by zero in the summary). Pinned in Task 1.
4. Native load failure (Core ML compile error) → `detect()` resolves `{ status: "unavailable" }` as today, not an unhandled rejection. Existing `detect` try/catch; Task 2 test covers it.
5. `npm ci` on EAS no longer pulls the `onnxruntime-c` pod → Pods step passes (it fails today: download.onnxruntime.ai cert). Checked in Task 3 via `npx expo prebuild --platform ios --no-install` + Podfile.lock grep.

---

### Task 1: Test photos only in WL_TESTSET builds

**Files:**
- Modify: `metro.config.js`
- Create: `assets/warnings-testset-stub.ts`
- Modify: `app/dev-warnings.tsx` (`runTestSet`, `Credits`)
- Modify: `ml/warning-lights/tools/make_app_testset.py` (header docstring only)
- Modify: `assets/warnings-testset/index.ts` (generated header comment: same wording as the script)
- Test: `tests/metro-testset.test.ts`

**Interfaces:**
- Produces: `assets/warnings-testset-stub.ts` exporting `TESTSET = { sets: [] as string[], photos: [] as typeof import("./warnings-testset").TESTSET.photos }` and `TESTSET_ASSETS: number[] = []` (same export shape as `assets/warnings-testset/index.ts`).
- Produces: `metro.config.js` `config.resolver.resolveRequest` that maps any import resolving to `assets/warnings-testset/index.ts` onto the stub when `process.env.WL_TESTSET !== "1"`, otherwise defers to `context.resolveRequest`.

- [ ] **Step 1: Write the failing test** `tests/metro-testset.test.ts`

```ts
// load metro.config.js fresh per env value; call resolver.resolveRequest with a fake context whose
// resolveRequest returns { type: "sourceFile", filePath: <abs path of assets/warnings-testset/index.ts> }
test("store bundles get the empty test set", () => {
  // WL_TESTSET unset
  expect(resolve("../assets/warnings-testset").filePath).toMatch(/assets\/warnings-testset-stub\.ts$/);
});
test("WL_TESTSET=1 bundles the photos", () => {
  expect(resolve("../assets/warnings-testset").filePath).toMatch(/assets\/warnings-testset\/index\.ts$/);
});
test("other modules resolve normally", () => {
  expect(resolve("../src/warnings/detect").filePath).toBe(/* what the fake context returned */);
});
```

- [ ] **Step 2: Run it** — `npx jest tests/metro-testset.test.ts` → FAIL (`resolveRequest` undefined).
- [ ] **Step 3: Implement** the resolver in `metro.config.js` and the stub file. Match on the resolved `filePath`, not the import string, so every relative spelling is caught.
- [ ] **Step 4: Dev screen** — in `runTestSet`, when `TESTSET.photos.length === 0` call `say("test set not in this build (bundle with WL_TESTSET=1)")` and return before the loop. `Credits` renders nothing when the list is empty.
- [ ] **Step 5: Docs** — script + index header: "Bundled only when `WL_TESTSET=1` at bundle time (metro.config.js); store builds and OTAs get an empty set. For an on-phone gate run: `WL_TESTSET=1 npx eas build --profile preview`."
- [ ] **Step 6: Run** `npx jest tests/metro-testset.test.ts` → PASS; `npm test` → all pass.
- [ ] **Step 7: Commit** `perf(warnings): keep test photos out of store bundles`

### Task 2: Warning-light reader is Core ML only

**Files:**
- Modify: `src/warnings/detect.ts` — delete `Ort`/`Session` types, `ort()`, `MODEL_ASSET`, `BLOBS_ASSET`, `Sessions`, `getSessions`, `loadSessions`, `modelPath`, `loadImage`, `runView`, `photoBlobs`, `subImage`, `photoViews`, `readPhoto`, `ReadOpts.coreml`/`threads`, `Engine`, `UriOpts.engine`; keep `MODELS` (native path uses it), `breathe`, `fuseViews`, `lampTops`, native path, warm-up, `toDetections`, `detect`. Update the file header comment (native module required lazily; no onnxruntime).
- Modify: `app/dev-warnings.tsx` — drop the Engine/coreml/threads choices and `Settings.engine/coreml/threads`; label is `Core ML ${units}`.
- Delete: `src/warnings/pixels.ts`, `src/warnings/blobs.ts`, `assets/models/` (`wl.onnx`, `wl-blobs.onnx`), `tools/warnings-parity.ts`, `tools/warnings-phone-sim.ts`, `tests/warnings-base64.test.ts`, `tests/warnings-viewfeeds.test.ts`, `tests/warnings-blobs.test.ts`, `tests/warnings-model-path.test.ts`, `tests/fixtures/warnings-viewfeeds.json`, `tests/fixtures/warnings-blobs.json`
- Modify: `metro.config.js` — drop the `onnx` assetExts line and its comment.
- Modify: `app.json` — remove `"onnxruntime-react-native"` from `plugins`.
- Modify: `package.json` / `package-lock.json` — `npm uninstall onnxruntime-react-native onnxruntime-node jpeg-js` (jpeg-js is used only by `loadImage` and the deleted parity tool).
- Modify: `tests/warnings-native-path.test.ts` — remove the two `wl.onnx`/`wl-blobs.onnx` mocks.
- Test: `tests/warnings-native-path.test.ts` (new cases)

**Interfaces:**
- Produces: `canDetect(force = false): boolean` = `(WARNING_CAMERA || force) && WlDetector !== null`.
- Produces: `readPhotoUri(uri: string, opts: UriOpts)` where `UriOpts = { units?: string; minSide?: number; timing?: Timing; onProgress?: (done: number, total: number) => void; signal?: { cancelled: boolean } }`; throws `"native detector not in this build"` when `WlDetector` is null.

- [ ] **Step 1: Write failing tests** in `tests/warnings-native-path.test.ts` (separate `jest.isolateModules` block with `WlDetector: null`):

```ts
test("no native module: canDetect is false, even forced", () => {
  expect(canDetect(true)).toBe(false);
});
test("no native module: readPhotoUri rejects", async () => {
  await expect(readPhotoUri("file:///x.jpg")).rejects.toThrow("native detector not in this build");
});
test("native load failure: detect does not throw", async () => {
  // WlDetector.load rejects once
  await expect(detect("file:///x.jpg", { force: true })).resolves.toEqual({ status: "unavailable" });
});
```

- [ ] **Step 2: Run** `npx jest tests/warnings-native-path.test.ts` → the first test FAILS while `ort()` still finds `onnxruntime-react-native`.
- [ ] **Step 3: Implement** the deletions/edits listed under Files.
- [ ] **Step 4: Check nothing still points at removed code** — `git grep -n "onnxruntime\|wl\.onnx\|wl-blobs\|warnings/pixels\|warnings/blobs\|loadImage\|readPhoto\b\|engine:" -- src app tools tests metro.config.js app.json package.json` → no hits.
- [ ] **Step 5: Run** `npx tsc --noEmit` → clean; `npm test` → all pass.
- [ ] **Step 6: Commit** `perf(warnings): drop onnxruntime fallback, Core ML only`

### Task 3: Verify the bundle and native config; record it

**Files:**
- Modify: `src/whatsnew/state.ts` — `NO_RELEASE = ["1.3.3"]` together with `app.json` `version` → `1.3.3` (buildNumber left to the ship flow).
- Modify: `ml/warning-lights/RESULTS.md` — one line under the parity section: app parity tools removed 2026-11-28 with the onnxruntime path; phone gate = dev screen test set in a `WL_TESTSET=1` build.
- Modify: `ml/warning-lights/tools/make_app_models.py` — header: output no longer used by the app (kept for reference).
- Modify: `docs/superpowers/specs/2026-08-26-funnel-comparability-register.md` — entry for 1.3.3 "size trim, no funnel effect expected" (date filled when it ships).

- [ ] **Step 1: Bundle check** — `rm -rf dist && npx expo export --platform ios` then `find dist -name "*.jpg" | grep -c check` → `0`, `find dist -name "*.onnx"` → nothing, `du -sh dist` → about 20 MB less than today's 56 MB.
- [ ] **Step 2: Native config check** — `npx expo prebuild --platform ios --no-install --clean` into a throwaway checkout (or `git stash` after), `grep -c onnxruntime ios/Podfile*` → `0`; delete the generated `ios/` afterwards.
- [ ] **Step 3: Version + docs** edits above; `npx jest tests/whatsnew-state.test.ts` → PASS.
- [ ] **Step 4: Commit** `chore: 1.3.3 size trim (fixes-only), docs`
- [ ] **Step 5: Stop and report to the user.** The native build (`npm run ship:build`), measuring its `.ipa`, TestFlight check of a warning-light scan, and submission each wait for the user's go.
