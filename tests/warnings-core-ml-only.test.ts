// The warning-light reader runs on Core ML only (modules/wl-detector). Without the native module there is no
// detector at all: the warning screen falls back to the tap-a-symbol picker.
const mockNative: { WlDetector: unknown } = { WlDetector: null };
jest.mock("../modules/wl-detector", () => mockNative);

function load(): typeof import("../src/warnings/detect") {
  let m: typeof import("../src/warnings/detect") | undefined;
  jest.isolateModules(() => {
    m = require("../src/warnings/detect");
  });
  return m!;
}

afterEach(() => {
  mockNative.WlDetector = null;
});

test("no native module: canDetect is false, even forced", () => {
  expect(load().canDetect(true)).toBe(false);
});

test("no native module: readPhotoUri rejects", async () => {
  await expect(load().readPhotoUri("file:///x.jpg")).rejects.toThrow("native detector not in this build");
});

test("native load failure: detect resolves unavailable", async () => {
  mockNative.WlDetector = {
    load: jest.fn(async () => {
      throw new Error("Core ML compile failed");
    }),
    open: jest.fn(),
    blobs: jest.fn(),
    run: jest.fn(),
    close: jest.fn(),
  };
  await expect(load().detect("file:///x.jpg", { force: true })).resolves.toEqual({ status: "unavailable" });
});
