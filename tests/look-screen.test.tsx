import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { Text } from "react-native";

/** The one-time look choice. */
(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const navigated: string[] = [];
jest.mock("expo-router", () => ({
  useRouter: () => ({
    push: (to: string) => navigated.push(to),
    replace: (to: string) => navigated.push(`replace:${to}`),
    back: () => navigated.push("back"),
    canGoBack: () => true,
  }),
  useLocalSearchParams: () => mockParams,
}));
let mockParams: Record<string, string> = {};
jest.mock("../src/db/client", () => {
  const Sqlite = require("better-sqlite3");
  const db = new Sqlite(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      runSync: (sql: string, p: unknown[] = []) => db.prepare(sql).run(...p),
      getFirstSync: (sql: string, p: unknown[] = []) => db.prepare(sql).get(...p) ?? null,
      getAllSync: (sql: string, p: unknown[] = []) => db.prepare(sql).all(...p),
    }),
  };
});
jest.mock("expo-haptics", () => ({
  selectionAsync: jest.fn(async () => {}),
  impactAsync: jest.fn(async () => {}),
  ImpactFeedbackStyle: { Light: "light" },
}));
const tracked: [string, Record<string, unknown>][] = [];
jest.mock("../src/analytics", () => ({
  track: (event: string, props: Record<string, unknown>) => tracked.push([event, props]),
}));
jest.mock("../src/purchases", () => ({ isPro: async () => true }));
const mockReload = jest.fn(async () => {});
jest.mock("expo-updates", () => ({ reloadAsync: () => mockReload() }));

import Look from "../app/look";
import { getDb } from "../src/db/client";
import { getState, setState } from "../src/db/state";
import { resetDesignCache } from "../src/design/theme";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));
beforeEach(() => {
  navigated.length = 0;
  tracked.length = 0;
  mockReload.mockClear();
  mockParams = {};
  getDb().runSync("DELETE FROM app_state", []);
  resetDesignCache();
});

async function render(): Promise<TestRenderer.ReactTestRenderer> {
  let tree!: TestRenderer.ReactTestRenderer;
  await act(async () => {
    tree = TestRenderer.create(createElement(Look) as ReactElement);
  });
  return tree;
}
const texts = (tree: TestRenderer.ReactTestRenderer) =>
  tree.root.findAllByType(Text).map((n) => [n.props.children].flat().join(""));
const option = (tree: TestRenderer.ReactTestRenderer, label: string) =>
  tree.root.find((n) => n.props.accessibilityRole === "button" && n.props.accessibilityLabel === label && typeof n.props.onPress === "function");

test("shows both looks, marks the current one, and is stamped as asked on arrival", async () => {
  setState("experiment.app_design", "redesign");
  const tree = await render();
  const all = texts(tree);
  expect(all).toContain("Pick your look");
  expect(all).toContain("Mascot");
  expect(all).toContain("Classic");
  expect(all).toContain("Current");
  expect(getState("design.look_asked")).not.toBeNull();
  expect(tracked).toContainEqual(["look_prompt_shown", { current: "redesign", pro: true }]);
});

test("keeping the current look writes it, doesn't reload and goes to the garage", async () => {
  setState("experiment.app_design", "redesign");
  const tree = await render();
  await act(async () => option(tree, "Mascot").props.onPress());
  expect(getState("design.theme")).toBe("redesign");
  expect(mockReload).not.toHaveBeenCalled();
  expect(navigated).toEqual(["replace:/"]);
  expect(tracked.map(([e]) => e)).not.toContain("theme_changed");
  expect(getState("design.look_switched")).toBeNull();
  expect(tracked).toContainEqual(["look_prompt_answered", { current: "redesign", chosen: "redesign", pro: true }]);
});

test("picking the other look stores it, logs the switch and reloads", async () => {
  setState("experiment.app_design", "redesign");
  const tree = await render();
  await act(async () => option(tree, "Classic").props.onPress());
  expect(getState("design.theme")).toBe("classic");
  expect(tracked).toContainEqual(["theme_changed", { from: "redesign", to: "classic", source: "prompt" }]);
  expect(mockReload).toHaveBeenCalledTimes(1);
  // The launch after the reload skips What's new and the win-back.
  expect(getState("design.look_switched")).not.toBeNull();
});

test("the screen claims the top safe area (no native header above it)", async () => {
  const tree = await render();
  const screen = tree.root.find((n) => Array.isArray(n.props.edges));
  expect(screen.props.edges).toEqual(expect.arrayContaining(["top", "bottom"]));
});

describe("from Settings", () => {
  beforeEach(() => {
    mockParams = { from: "settings" };
  });

  test("shows both previews with a Cancel, and isn't logged as the launch prompt", async () => {
    setState("experiment.app_design", "redesign");
    const tree = await render();
    const all = texts(tree);
    expect(all).toContain("Choose a look");
    expect(all).toContain("Mascot");
    expect(all).toContain("Classic");
    expect(all).toContain("Cancel");
    expect(tracked.map(([e]) => e)).not.toContain("look_prompt_shown");
  });

  test("Cancel goes back and changes nothing", async () => {
    setState("experiment.app_design", "redesign");
    const tree = await render();
    const cancel = tree.root.find((n) => n.props.accessibilityRole === "button" && n.props.accessibilityLabel === "Cancel" && typeof n.props.onPress === "function");
    await act(async () => cancel.props.onPress());
    expect(navigated).toEqual(["back"]);
    expect(getState("design.theme")).toBeNull();
  });

  test("keeping the current look goes back to Settings without a reload", async () => {
    setState("experiment.app_design", "redesign");
    const tree = await render();
    await act(async () => option(tree, "Mascot").props.onPress());
    expect(navigated).toEqual(["back"]);
    expect(mockReload).not.toHaveBeenCalled();
  });

  test("switching logs it as a Settings change and reloads", async () => {
    setState("experiment.app_design", "redesign");
    const tree = await render();
    await act(async () => option(tree, "Classic").props.onPress());
    expect(getState("design.theme")).toBe("classic");
    expect(tracked).toContainEqual(["theme_changed", { from: "redesign", to: "classic", source: "settings" }]);
    expect(tracked.map(([e]) => e)).not.toContain("look_prompt_answered");
    expect(mockReload).toHaveBeenCalledTimes(1);
  });
});

test("each look is previewed with a picture of its own garage", async () => {
  const { Image } = require("react-native");
  const tree = await render();
  expect(tree.root.findAllByType(Image)).toHaveLength(2);
});
