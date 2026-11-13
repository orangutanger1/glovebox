jest.mock("../assets/models/wl-d.onnx", () => 1, { virtual: true });
jest.mock("../assets/models/wl-e.onnx", () => 2, { virtual: true });
jest.mock("../assets/models/wl-blobs.onnx", () => 3, { virtual: true });
import { modelPath } from "../src/warnings/detect";

describe("modelPath", () => {
  it("turns an encoded file URI into a plain path", () => {
    expect(modelPath("file:///var/mobile/Library/Application%20Support/.expo-internal/a.onnx")).toBe(
      "/var/mobile/Library/Application Support/.expo-internal/a.onnx",
    );
  });
  it("leaves other URIs alone", () => {
    expect(modelPath("https://x/a.onnx")).toBe("https://x/a.onnx");
  });
});
