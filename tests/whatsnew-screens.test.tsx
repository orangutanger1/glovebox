import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";

/**
 * "What's new" and Apple's review prompt that follows it.
 */
(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const navigated: string[] = [];
let mockParams: Record<string, string> = {};
jest.mock("expo-router", () => ({
  useRouter: () => ({
    push: (to: string) => navigated.push(to),
    replace: (to: string) => navigated.push(`replace:${to}`),
    back: () => navigated.push("back"),
    canGoBack: () => true,
  }),
  useLocalSearchParams: () => mockParams,
}));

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
  ImpactFeedbackStyle: { Light: "light", Heavy: "heavy" },
}));
const tracked: [string, Record<string, unknown>][] = [];
jest.mock("../src/analytics", () => ({
  track: (event: string, props: Record<string, unknown>) => tracked.push([event, props]),
}));
const mockRequestReview = jest.fn(async () => {});
jest.mock("expo-store-review", () => ({
  hasAction: async () => true,
  requestReview: () => mockRequestReview(),
}));
jest.mock("../src/feedback", () => ({ openFeedback: jest.fn(async () => {}) }));

import WhatsNew from "../app/whatsnew";
import { getDb } from "../src/db/client";
import { getState, setState } from "../src/db/state";
import { getDueRelease } from "../src/whatsnew";
import { RELEASES, WHATS_NEW_SEEN_KEY } from "../src/whatsnew/state";

/** The newest release: the one a launch is due. */
const LATEST = RELEASES[RELEASES.length - 1].id;
import { RATE_SCREEN_RATED_KEY } from "../src/review/state";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));

beforeEach(() => {
  navigated.length = 0;
  tracked.length = 0;
  mockRequestReview.mockClear();
  getDb().runSync("DELETE FROM app_state", []);
  getDb().runSync("DELETE FROM vehicles", []);
  getDb().runSync(
    "INSERT INTO vehicles (id, name, created_at) VALUES (?, ?, ?)",
    ["v1", "Civic", "2026-09-01T00:00:00.000Z"]
  );
});

function render(screen: () => ReactElement | null): TestRenderer.ReactTestRenderer {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(screen) as ReactElement);
  });
  return tree;
}

const button = (tree: TestRenderer.ReactTestRenderer, label: string) =>
  tree.root.find((n) => typeof n.type === "function" && n.type.name === "Button" && n.props.label === label);

test("an install from before the release is due it; a newer one is not", () => {
  expect(getDueRelease()?.id).toBe(LATEST);
  getDb().runSync("UPDATE vehicles SET created_at = ?", ["2026-11-28T00:00:00.000Z"]);
  expect(getDueRelease()).toBeNull();
});

const texts = (tree: TestRenderer.ReactTestRenderer) =>
  tree.root
    .findAll((n) => (n.type as unknown) === "Text" || (n.type as { displayName?: string }).displayName === "Text")
    .map((n) => [n.props.children].flat().join(""));

test("an install that missed two releases is told about both, newest first", () => {
  mockParams = { release: "1.3.2" };
  const all = texts(render(WhatsNew)).join("|");
  expect(all.indexOf("Read a dashboard warning light")).toBeGreaterThan(-1);
  expect(all.indexOf("Reminders a week ahead")).toBeGreaterThan(all.indexOf("Read a dashboard warning light"));
});

test("an install that saw the October release hears only about the new one", () => {
  setState(WHATS_NEW_SEEN_KEY, "2026.11");
  mockParams = { release: "1.3.2" };
  const all = texts(render(WhatsNew)).join("|");
  expect(all).toContain("Read a dashboard warning light");
  expect(all).not.toContain("Reminders a week ahead");
});

test("from Settings it goes back to Settings and never asks for a rating", () => {
  jest.useFakeTimers();
  mockParams = { release: "1.3.2", from: "settings" };
  const tree = render(WhatsNew);
  act(() => button(tree, "Continue").props.onPress());
  expect(navigated).toEqual(["back"]);
  act(() => jest.runAllTimers());
  expect(mockRequestReview).not.toHaveBeenCalled();
  jest.useRealTimers();
});

test("from Settings it is the update log: every release, newest first, each dated", () => {
  setState(WHATS_NEW_SEEN_KEY, LATEST);
  mockParams = { release: LATEST, from: "settings" };
  const all = texts(render(WhatsNew)).join("|");
  const newest = all.indexOf("Today, across all your cars");
  const warnings = all.indexOf("Read a dashboard warning light");
  const reminders = all.indexOf("Reminders a week ahead");
  expect(newest).toBeGreaterThan(-1);
  expect(warnings).toBeGreaterThan(newest);
  expect(reminders).toBeGreaterThan(warnings);
  expect(all).toContain("Nov 26, 2026");
  expect(all).toContain("Nov 23, 2026");
  expect(all).toContain("Oct 25, 2026");
  expect(all).not.toContain("Since you set up Wrenchy:");
});

test("What's new is marked seen, goes to the garage, then Apple's prompt is asked", async () => {
  jest.useFakeTimers();
  mockParams = { release: LATEST };
  const tree = render(WhatsNew);
  expect(getState(WHATS_NEW_SEEN_KEY)).toBe(LATEST);
  expect(getDueRelease()).toBeNull();
  act(() => button(tree, "Continue").props.onPress());
  expect(navigated).toEqual(["replace:/"]);
  expect(mockRequestReview).not.toHaveBeenCalled();
  await act(async () => {
    await jest.runAllTimersAsync();
  });
  expect(mockRequestReview).toHaveBeenCalledTimes(1);
  expect(tracked.map(([e, p]) => `${e}:${p.trigger ?? ""}`)).toEqual([
    "whats_new_shown:",
    "whats_new_closed:",
    "review_prompt:whats_new",
  ]);
  jest.useRealTimers();
});

test("no prompt within a year of a Rate tap on the old rate screen", async () => {
  jest.useFakeTimers();
  setState(RATE_SCREEN_RATED_KEY, new Date().toISOString());
  mockParams = { release: "1.3.2" };
  const tree = render(WhatsNew);
  act(() => button(tree, "Continue").props.onPress());
  await act(async () => {
    await jest.runAllTimersAsync();
  });
  expect(navigated).toEqual(["replace:/"]);
  expect(mockRequestReview).not.toHaveBeenCalled();
  jest.useRealTimers();
});
