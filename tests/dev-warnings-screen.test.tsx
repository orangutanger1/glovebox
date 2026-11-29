// The tester-only detector screen in a store build: no test photos bundled, and possibly no native module.
import { createElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { pressable, texts } from "./screen";

let mockNative = true;
jest.mock("../src/warnings/detect", () => ({ nativeAvailable: () => mockNative, readPhotoUri: jest.fn() }));
let mockPhotos: unknown[] = [];
jest.mock("../assets/warnings-testset", () => ({ TESTSET: { sets: [], photos: mockPhotos }, TESTSET_ASSETS: [] }));

function render() {
  const Screen = require("../app/dev-warnings").default;
  let r!: TestRenderer.ReactTestRenderer;
  act(() => {
    r = TestRenderer.create(createElement(Screen));
  });
  return r;
}

beforeEach(() => {
  mockNative = true;
  mockPhotos.length = 0;
});

test("no photos in the build: the test-set button says so and is off", () => {
  const r = render();
  expect(texts(r)).toContain("Run test set (not in this build)");
  expect(pressable(r, "Run test set (not in this build)").props.disabled).toBe(true);
});

test("photos bundled: the button counts them", () => {
  mockPhotos.push({}, {}, {});
  const r = render();
  expect(texts(r)).toContain("Run test set (3 labelled photos)");
  expect(pressable(r, "Run test set (3 labelled photos)").props.disabled).toBe(false);
});

test("no native module: nothing can run", () => {
  mockNative = false;
  mockPhotos.push({});
  const r = render();
  expect(pressable(r, "Pick photo, run 1x").props.disabled).toBe(true);
  expect(pressable(r, "Pick photo, run 5x").props.disabled).toBe(true);
  expect(pressable(r, "Run test set (1 labelled photos)").props.disabled).toBe(true);
});
