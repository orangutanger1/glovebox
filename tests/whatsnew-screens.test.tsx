import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";

/**
 * "What's new" and the rate screen that follows it.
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
const mockWrite = jest.fn(async () => {});
jest.mock("expo-store-review", () => ({
  hasAction: async () => true,
  requestReview: () => mockRequestReview(),
}));
jest.mock("../src/review", () => ({
  ...jest.requireActual("../src/review"),
  openWriteReview: () => mockWrite(),
}));
jest.mock("../src/review/proof", () => ({ fetchRatingProof: async () => null }));
jest.mock("../src/feedback", () => ({ openFeedback: jest.fn(async () => {}) }));

import WhatsNew from "../app/whatsnew";
import Rate from "../app/rate";
import { getDb } from "../src/db/client";
import { getState, setState } from "../src/db/state";
import { getDueRelease } from "../src/whatsnew";
import { WHATS_NEW_SEEN_KEY } from "../src/whatsnew/state";
import { RATE_SCREEN_RATED_KEY } from "../src/review/state";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));

beforeEach(() => {
  navigated.length = 0;
  tracked.length = 0;
  mockRequestReview.mockClear();
  mockWrite.mockClear();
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
  expect(getDueRelease()?.id).toBe("1.3.2");
  getDb().runSync("UPDATE vehicles SET created_at = ?", ["2026-11-24T00:00:00.000Z"]);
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

test("from Settings it goes back to Settings and never to the rate screen", () => {
  mockParams = { release: "1.3.2", from: "settings" };
  const tree = render(WhatsNew);
  act(() => button(tree, "Continue").props.onPress());
  expect(navigated).toEqual(["back"]);
});

test("What's new is marked seen and hands over to the rate screen", () => {
  mockParams = { release: "1.3.2" };
  const tree = render(WhatsNew);
  expect(getState(WHATS_NEW_SEEN_KEY)).toBe("1.3.2");
  expect(getDueRelease()).toBeNull();
  act(() => button(tree, "Continue").props.onPress());
  expect(navigated).toEqual(["replace:/rate?release=1.3.2"]);
});

test("skips the rate screen inside the cooldown", () => {
  setState(RATE_SCREEN_RATED_KEY, new Date().toISOString());
  mockParams = { release: "2026.11" };
  const tree = render(WhatsNew);
  act(() => button(tree, "Continue").props.onPress());
  expect(navigated).toEqual(["replace:/"]);
});

test("Rate asks, starts the cooldown and turns into Write a review", async () => {
  mockParams = { release: "2026.11" };
  const tree = render(Rate);
  await act(async () => {
    await button(tree, "Rate Wrenchy").props.onPress();
  });
  expect(mockRequestReview).toHaveBeenCalled();
  expect(getState(RATE_SCREEN_RATED_KEY)).not.toBeNull();
  act(() => button(tree, "Write a review").props.onPress());
  expect(mockWrite).toHaveBeenCalled();
  expect(tracked.map(([e, p]) => `${e}:${p.action ?? ""}`)).toEqual([
    "rate_screen_shown:",
    "review_prompt:",
    "rate_screen_action:rate",
    "rate_screen_action:write",
  ]);
});
