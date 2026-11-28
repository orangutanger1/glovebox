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
const mockDeleted: string[] = [];
jest.mock("../src/warnings/photos", () => ({
  takeWarningPhoto: async () => mockPhoto,
  warningPhotoUri: (n: string) => `file:///docs/warnings/${n}`,
  deleteWarningPhoto: (n: string) => mockDeleted.push(n),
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
  mockDeleted.length = 0;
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
  detections: symbols.map((symbol) => ({ symbol, score: 0.8, box: [0.1, 0.1, 0.05, 0.05], cands: [{ symbol, score: 0.8 }] })),
});
/** One lamp the detector read as `cands[0]`, with the other symbols it scored there. */
const lamp = (...cands: [string, number][]) => async () => ({
  status: "found",
  width: 1000,
  height: 800,
  detections: [{ symbol: cands[0][0], score: cands[0][1], box: [0.1, 0.1, 0.05, 0.05], cands: cands.map(([symbol, score]) => ({ symbol, score })) }],
});

/** Presses the `nth` control whose text is exactly `label` (each scanned card has its own colour chips). */
async function pressNth(tree: TestRenderer.ReactTestRenderer, label: string, nth: number): Promise<void> {
  const all = tree.root.findAll((n) => typeof n.props.onPress === "function" && texts(n).length === 1 && texts(n)[0] === label);
  // innermost only: a chip's wrapper and its pressable both carry onPress
  const hits = all.filter((n) => !all.some((m) => m !== n && n.findAll((k) => k === m).length > 0));
  await act(async () => {
    await hits[nth].props.onPress();
  });
}

test("renders the capture options", () => {
  const tree = render(WarningReader);
  const all = texts(tree);
  expect(all).toEqual(expect.arrayContaining(["Take a photo", "Choose a photo", "Pick from a list", "Ignition on, lights showing, hold steady."]));
});

test("without the detector only the picker shows", () => {
  mockCanDetect = false;
  const all = texts(render(WarningReader));
  expect(all).toContain("Pick from a list");
  expect(all).not.toContain("Take a photo");
  expect(all).not.toContain("Choose a photo");
});

test("camera permission denied: still on capture with the other ways in", async () => {
  mockPhoto = null;
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  expect(texts(tree)).toEqual(expect.arrayContaining(["Choose a photo", "Pick from a list"]));
  await press(tree, "Pick from a list");
  expect(navigated).toEqual(["replace:/vehicle/v1/warning-pick"]);
});

test("unsure result -> Didn't recognise text and the grid", async () => {
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  const all = texts(tree);
  expect(all).toContain("Didn't recognise that one");
  expect(all).toEqual(expect.arrayContaining(["Oil pressure", "Check engine", "Seat belt"]));
  expect(tracked.find(([e]) => e === "warning_scan_result")?.[1]).toMatchObject({ count: 0, fell_back: true });
});

test("check engine asks about flashing; Yes makes it stop-level", async () => {
  mockDetect = found("check_engine");
  const tree = render(WarningReader);
  await press(tree, "Choose a photo");
  await press(tree, "Yellow or amber");
  expect(texts(tree)).toContain("Is it flashing?");
  // unanswered is treated as flashing (never guess low)
  expect(texts(tree)).toContain("Get it seen today");
  await press(tree, "No, steady");
  expect(texts(tree)).toContain("Within about a week");
  await press(tree, "Yes");
  expect(texts(tree)).toContain("Get it seen today");
  expect(tracked.filter(([e]) => e === "warning_flashing_answered").map(([, p]) => p.answer)).toEqual(["no", "yes"]);
});

test("info symbol shows no Add to To-do", async () => {
  mockDetect = found("seat_belt");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Red");
  expect(texts(tree)).toContain("Seat belt");
  expect(texts(tree)).not.toContain("Add to To-do");
});

test("Done records each ticked card once, with remind from the switch", async () => {
  mockDetect = found("tpms", "oil_pressure", "seat_belt");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  const all = texts(tree);
  // most urgent first
  expect(all.indexOf("Oil pressure")).toBeLessThan(all.indexOf("Seat belt"));
  // each scanned card is checked first: tpms, oil pressure (stop, detection order), then seat belt
  await pressNth(tree, "Yellow or amber", 0);
  await pressNth(tree, "Red", 1);
  await pressNth(tree, "Red", 2);
  // switch the first card's reminder off (tpms: same level as oil pressure, so detection order holds)
  const sw = tree.root.findAll((n) => n.props.accessibilityLabel === "Remind me" && typeof n.props.onValueChange === "function")[0];
  act(() => sw.props.onValueChange(false));
  await press(tree, "Done");
  const saved = openWarnings("v1");
  expect(saved.map((w) => [w.symbol, w.remind]).sort()).toEqual([["oil_pressure", 1], ["tpms", 0]]);
  expect(saved.every((w) => w.photo === "p1.jpg")).toBe(true);
  expect(navigated).toEqual(["back"]);
  expect(tracked.filter(([e]) => e === "warning_added_to_todo")).toHaveLength(2);
});

test("unticking Add to To-do saves nothing for that card", async () => {
  mockDetect = found("charging");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Red");
  await press(tree, "Add to To-do");
  await press(tree, "Done");
  expect(openWarnings("v1")).toEqual([]);
});

test("picking from the grid leads to the same card", async () => {
  const pick = render(WarningPick);
  await press(pick, "Oil pressure");
  expect(navigated).toEqual(["replace:/vehicle/v1/warning?symbol=oil_pressure"]);
  mockParams = { id: "v1", symbol: "oil_pressure" };
  const tree = render(WarningReader);
  expect(texts(tree)).toEqual(expect.arrayContaining(["Oil pressure", "Get it seen today", "Add to To-do"]));
  await press(tree, "Done");
  expect(openWarnings("v1").map((w) => w.symbol)).toEqual(["oil_pressure"]);
});

test("a colour-decides symbol asks the colour", async () => {
  mockDetect = found("brake_system");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  expect(texts(tree)).toContain("What colour is it?");
  await press(tree, "Yellow or amber");
  expect(texts(tree)).toContain("Within about a week");
});

test("a scan that saves nothing deletes its photo; a saved one keeps it", async () => {
  mockDetect = found("charging");
  let tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Red");
  await press(tree, "Add to To-do");
  await press(tree, "Done");
  expect(mockDeleted).toEqual(["p1.jpg"]);

  mockDeleted.length = 0;
  mockPhoto = "p2.jpg";
  tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Red");
  await press(tree, "Done");
  act(() => tree.unmount());
  expect(mockDeleted).toEqual([]);
});

test("leaving the reader without Done deletes the photo", async () => {
  mockPhoto = "p3.jpg";
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  act(() => tree.unmount());
  expect(mockDeleted).toEqual(["p3.jpg"]);
});

// 2026-11-26: an amber check-engine lamp was read as the charging light and the card said "see a mechanic today".
test("a scanned light says nothing until its colour is answered; the colour picks the matching symbol", async () => {
  mockDetect = lamp(["charging", 0.6], ["check_engine", 0.4]);
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  let all = texts(tree);
  expect(all).toContain("Check the symbol matches the light in your photo, then tap its colour.");
  expect(all).not.toContain("Get it seen today");
  expect(all).not.toContain("Add to To-do");
  await press(tree, "Yellow or amber");
  all = texts(tree);
  expect(all).toContain("Check engine");
  expect(all).not.toContain("Battery / charging");
  expect(all).toContain("Is it flashing?");
  expect(tracked.find(([e]) => e === "warning_scan_checked")?.[1]).toMatchObject({ detected: "charging", shown: "check_engine", colour: "amber", changed: true });
});

test("a close look-alike is offered and can be switched to", async () => {
  mockDetect = lamp(["brake_system", 0.6], ["tpms", 0.5]);
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  expect(texts(tree)).toContain("Or is it one of these?");
  await press(tree, "Tire pressure");
  await press(tree, "Yellow or amber");
  const all = texts(tree);
  // the card names tyre pressure; brake system is now the offered alternative
  expect(all[1]).toBe("Tire pressure");
  expect(all.indexOf("Brake system")).toBeGreaterThan(all.indexOf("Or is it one of these?"));
  await press(tree, "Done");
  expect(openWarnings("v1").map((w) => w.symbol)).toEqual(["tpms"]);
});

test("no symbol lit in the answered colour: the card says so and saves nothing", async () => {
  mockDetect = lamp(["charging", 0.6]);
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Green, blue or white");
  const all = texts(tree);
  expect(all.some((x) => x.startsWith("No light we know looks like this"))).toBe(true);
  expect(all).not.toContain("Add to To-do");
  await press(tree, "Done");
  expect(openWarnings("v1")).toEqual([]);
});

test("an unchecked scanned light is not saved", async () => {
  mockDetect = found("oil_pressure");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "Done");
  expect(openWarnings("v1")).toEqual([]);
});

test("None of these drops the card and opens the list", async () => {
  mockDetect = lamp(["charging", 0.6]);
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await press(tree, "None of these");
  expect(texts(tree)).toContain("Didn't recognise that one");
  expect(tracked.find(([e]) => e === "warning_scan_rejected")?.[1]).toMatchObject({ detected: "charging" });
});

test("None of these on one of several cards removes only that card and stays on results", async () => {
  mockDetect = found("charging", "oil_pressure");
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  await pressNth(tree, "None of these", 0);
  const all = texts(tree);
  expect(all).not.toContain("Didn't recognise that one");
  expect(all).toContain("Oil pressure");
  expect(all).not.toContain("Battery / charging");
});

test("two distinct lamps with the same top guess both stay visible; saving dedupes by symbol", async () => {
  mockDetect = async () => ({
    status: "found",
    width: 1000,
    height: 800,
    detections: [
      { symbol: "brake_system", score: 0.7, box: [0.1, 0.1, 0.05, 0.05], cands: [{ symbol: "brake_system", score: 0.7 }] },
      { symbol: "brake_system", score: 0.6, box: [0.5, 0.1, 0.05, 0.05], cands: [{ symbol: "brake_system", score: 0.6 }, { symbol: "parking_brake", score: 0.5 }] },
    ],
  });
  const tree = render(WarningReader);
  await press(tree, "Take a photo");
  expect(texts(tree).filter((x) => x === "Brake system")).toHaveLength(2);
  await pressNth(tree, "Red", 0);
  await pressNth(tree, "Red", 1);
  await press(tree, "Done");
  expect(openWarnings("v1").map((w) => w.symbol)).toEqual(["brake_system"]);
});

test("a photo too small to read says so instead of guessing", async () => {
  mockDetect = async () => ({ status: "small" });
  const tree = render(WarningReader);
  await press(tree, "Choose a photo");
  expect(texts(tree)).toContain("Photo too small to read");
});
