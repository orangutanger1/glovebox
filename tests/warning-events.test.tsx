import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { press, texts } from "./screen";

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
  Stack: { Screen: () => null },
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
  notificationAsync: jest.fn(async () => {}),
  NotificationFeedbackType: { Success: "success", Warning: "warning" },
  ImpactFeedbackStyle: { Light: "light", Heavy: "heavy" },
}));
const tracked: [string, Record<string, unknown>][] = [];
jest.mock("../src/analytics", () => ({
  track: (event: string, props: Record<string, unknown>) => tracked.push([event, props]),
}));

let mockCanDetect = true;
let mockDetect: () => Promise<unknown> = async () => ({ status: "unsure" });
jest.mock("../src/warnings/detect", () => ({
  canDetect: () => mockCanDetect,
  detect: () => mockDetect(),
}));
let mockPhoto: string | null = "p1.jpg";
jest.mock("../src/warnings/photos", () => ({
  takeWarningPhoto: async () => mockPhoto,
  warningPhotoUri: (n: string) => `file:///docs/warnings/${n}`,
}));
jest.mock("../src/warnings/art", () => ({ SYMBOL_ART: new Proxy({}, { get: () => 1 }) }));

import WarningReader from "../app/vehicle/[id]/warning";
import WarningPick from "../app/vehicle/[id]/warning-pick";
import { getDb } from "../src/db/client";
import { openWarnings } from "../src/db/warnings";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));

beforeEach(() => {
  navigated.length = 0;
  tracked.length = 0;
  mockParams = { id: "v1" };
  mockCanDetect = true;
  mockPhoto = "p1.jpg";
  mockDetect = async () => ({ status: "unsure" });
  getDb().runSync("DELETE FROM warning_lights", []);
  getDb().runSync("DELETE FROM vehicles", []);
  getDb().runSync("INSERT INTO vehicles (id, name, created_at) VALUES (?, ?, ?)", ["v1", "Civic", "2026-01-01T00:00:00.000Z"]);
});

function render(screen: () => ReactElement | null): TestRenderer.ReactTestRenderer {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(screen) as ReactElement);
  });
  return tree;
}

const found = (...symbols: string[]) => async () => ({
  status: "found",
  width: 1000,
  height: 800,
  detections: symbols.map((symbol) => ({ symbol, score: 0.8, box: [0.1, 0.1, 0.05, 0.05] })),
});



// Every warning event carries only these props, all primitives: no photo, no location, no free text.
const PROPS: Record<string, string[]> = {
  warning_scan_started: ["input", "source"],
  warning_scan_result: ["classes", "count", "fell_back", "max_severity", "ms"],
  warning_flashing_answered: ["answer"],
  warning_added_to_todo: ["remind", "severity", "symbol"],
};

function checkShapes() {
  for (const [event, props] of tracked) {
    expect({ event, keys: Object.keys(props).sort() }).toEqual({ event, keys: PROPS[event] });
    for (const v of Object.values(props)) expect(["string", "number", "boolean"]).toContain(typeof v);
    for (const v of Object.values(props)) if (typeof v === "string") expect(v).not.toMatch(/file:|\.jpg|\//);
  }
}

test("camera scan that finds lights: started, result, flashing answer, added", async () => {
  mockDetect = found("check_engine", "oil_pressure");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "No, steady");
  await press(tree, "Done");
  checkShapes();
  expect(tracked[0]).toEqual(["warning_scan_started", { source: "vehicle", input: "camera" }]);
  expect(tracked[1]).toEqual([
    "warning_scan_result",
    { count: 2, classes: "check_engine,oil_pressure", max_severity: "stop", ms: expect.any(Number), fell_back: false },
  ]);
  expect(tracked).toContainEqual(["warning_flashing_answered", { answer: "no" }]);
  expect(tracked.filter(([e]) => e === "warning_added_to_todo").map(([, p]) => p)).toEqual(
    expect.arrayContaining([
      { symbol: "oil_pressure", severity: "stop", remind: true },
      { symbol: "check_engine", severity: "soon", remind: true },
    ]),
  );
});

test("library scan that reads nothing reports the fall-back", async () => {
  const tree = render(WarningReader);
  await press(tree, "Choose a photo");
  checkShapes();
  expect(tracked).toEqual([
    ["warning_scan_started", { source: "vehicle", input: "library" }],
    ["warning_scan_result", { count: 0, classes: "", max_severity: "none", ms: expect.any(Number), fell_back: true }],
  ]);
});

test("the picker path reports input picker", async () => {
  const tree = render(WarningReader);
  await press(tree, "Pick from a list");
  checkShapes();
  expect(tracked).toEqual([["warning_scan_started", { source: "vehicle", input: "picker" }]]);
});

test("a cancelled photo sends nothing", async () => {
  mockPhoto = null;
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  expect(tracked).toEqual([]);
});
