// The Settings look switch sits on top of the assigned `app_design` arm and
// never rewrites it.
const mockStore = new Map<string, string>();
let mockArm: string | null = null;

jest.mock("../src/db/state", () => ({
  getState: (k: string) => mockStore.get(k) ?? null,
  setState: (k: string, v: string) => void mockStore.set(k, v),
  deleteState: (...ks: string[]) => ks.forEach((k) => mockStore.delete(k)),
}));
jest.mock("../src/experiments", () => ({ getVariant: () => mockArm }));

import {
  getThemeOverride,
  isRedesign,
  resetDesignCache,
  setThemeOverride,
  themeProperties,
} from "../src/design/theme";

beforeEach(() => {
  mockStore.clear();
  mockArm = null;
  resetDesignCache();
});

test("with no choice the assigned arm decides, and an unassigned install is classic", () => {
  expect(isRedesign()).toBe(false);
  resetDesignCache();
  mockArm = "redesign";
  expect(isRedesign()).toBe(true);
  expect(themeProperties()).toEqual({ theme: "redesign", theme_override: false });
});

test("a choice beats the arm in both directions and is reported as an override", () => {
  mockArm = "redesign";
  expect(isRedesign()).toBe(true);
  setThemeOverride("classic");
  expect(isRedesign()).toBe(false);
  expect(themeProperties()).toEqual({ theme: "classic", theme_override: true });

  mockArm = "classic";
  setThemeOverride("redesign");
  expect(isRedesign()).toBe(true);
});

test("the experiment row is never written by a switch", () => {
  setThemeOverride("redesign");
  expect([...mockStore.keys()]).toEqual(["design.theme"]);
});

test("clearing the choice hands the look back to the arm; junk reads as no choice", () => {
  mockArm = "redesign";
  setThemeOverride("classic");
  setThemeOverride(null);
  expect(getThemeOverride()).toBeNull();
  expect(isRedesign()).toBe(true);

  mockStore.set("design.theme", "neon");
  resetDesignCache();
  expect(getThemeOverride()).toBeNull();
  expect(isRedesign()).toBe(true);
});
