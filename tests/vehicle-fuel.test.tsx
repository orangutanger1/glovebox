import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";

/**
 * The fuel section on the vehicle screen.
 *
 * Two things a render proves and the arithmetic cannot. First, that the states
 * before a figure exists say what is still needed: a dash where a number
 * belongs reads as a broken calculation, and a user whose first fill produced
 * nothing has to be told the second full tank is where the figure arrives.
 * Second, that fuel and service history stay apart — interleaved, the oil
 * change is buried under forty fill-ups by spring.
 */
(
  globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
).IS_REACT_ACT_ENVIRONMENT = true;

const navigated: string[] = [];
jest.mock("expo-router", () => ({
  useRouter: () => ({
    push: (to: string) => navigated.push(to),
    replace: (to: string) => navigated.push(`replace:${to}`),
    back: () => navigated.push("back"),
    canGoBack: () => true,
  }),
  useLocalSearchParams: () => ({ id: "v1" }),
  useFocusEffect: (cb: () => void | (() => void)) => {
    const { useEffect } = require("react");
    useEffect(() => cb(), [cb]);
  },
  Stack: { Screen: () => null },
}));

jest.mock("../src/db/client", () => {
  const Sqlite = require("better-sqlite3");
  const db = new Sqlite(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      runSync: (sql: string, params: unknown[] = []) => db.prepare(sql).run(...params),
      getFirstSync: (sql: string, params: unknown[] = []) =>
        db.prepare(sql).get(...params) ?? null,
      getAllSync: (sql: string, params: unknown[] = []) => db.prepare(sql).all(...params),
    }),
  };
});

jest.mock("react-native-purchases-ui", () => ({
  __esModule: true,
  default: {},
}));
jest.mock("react-native-purchases", () => ({ __esModule: true, default: {} }));
jest.mock("expo-notifications", () => ({
  requestPermissionsAsync: jest.fn(async () => ({ status: "granted" })),
  getPermissionsAsync: jest.fn(async () => ({ status: "granted" })),
  getAllScheduledNotificationsAsync: jest.fn(async () => []),
  cancelAllScheduledNotificationsAsync: jest.fn(async () => {}),
  scheduleNotificationAsync: jest.fn(async () => "id"),
  setNotificationHandler: jest.fn(),
  AndroidImportance: { DEFAULT: 3 },
  SchedulableTriggerInputTypes: { DATE: "date" },
}));
jest.mock("expo-haptics", () => ({
  selectionAsync: jest.fn(async () => {}),
  notificationAsync: jest.fn(async () => {}),
  impactAsync: jest.fn(async () => {}),
  NotificationFeedbackType: { Success: "success" },
  ImpactFeedbackStyle: { Light: "light", Heavy: "heavy" },
}));

// The US region makes the figures gallons and MPG, which is what the numbers
// below are written in.
jest.mock("../src/i18n/device", () => ({
  deviceRegion: () => "US",
  deviceLanguageTags: () => ["en-US"],
}));

import VehicleDetail from "../app/vehicle/[id]";
import { getDb } from "../src/db/client";
import { addFuelEntry } from "../src/db/fuel";
import { addRecord } from "../src/db/records";
import { formatEfficiency } from "../src/fuel/format";
import { t, setLanguage } from "../src/i18n";
import { setDistanceUnit } from "../src/units";
import { press, pressable, texts } from "./screen";

beforeAll(() => {
  setLanguage("en");
  setDistanceUnit("mi");
});

beforeEach(() => {
  navigated.length = 0;
  getDb().runSync("DELETE FROM fuel_entries", []);
  getDb().runSync("DELETE FROM service_records", []);
  getDb().runSync("DELETE FROM vehicles", []);
  getDb().runSync("INSERT INTO vehicles (id, name, odometer, created_at) VALUES (?, ?, ?, ?)", [
    "v1",
    "Civic",
    1000,
    "2026-01-01T00:00:00.000Z",
  ]);
});

const fill = (odometer: number, volume: number, extra: Partial<{ cost: number }> = {}) =>
  addFuelEntry({
    vehicle_id: "v1",
    filled_at: "2026-03-01T12:00:00.000Z",
    odometer,
    volume,
    full: true,
    ...extra,
  });

function render(): TestRenderer.ReactTestRenderer {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(VehicleDetail) as ReactElement);
  });
  // Fuel and the service history sit under History since 2026-11-26, when
  // Classic's vehicle screen took Mascot's To-do / Care plan / History split.
  const history = tree.root.find(
    (n) =>
      n.props.accessibilityRole === "tab" &&
      typeof n.props.onPress === "function" &&
      n.findAll((c) => c.props.children === t("redesign.car.tab.history")).length > 0
  );
  act(() => history.props.onPress());
  return tree;
}

test("with no fills the section says what to do rather than showing a dash", () => {
  const printed = texts(render());
  expect(printed).toContain(t("fuel.summary.needFirst"));
  expect(printed).not.toContain(t("fuel.summary.last"));
});

test("with one full fill it says the figure is one tank away", () => {
  // The state that reads as a broken app if it is not explained: the user
  // logged a fill and got no number back.
  fill(1200, 12);
  const printed = texts(render());
  expect(printed).toContain(t("fuel.summary.needSecond"));
});

test("with two full fills it shows the last tank and the average", () => {
  fill(1000, 10);
  fill(1300, 10);
  const printed = texts(render());
  expect(printed).toContain(t("fuel.summary.last"));
  expect(printed).toContain(formatEfficiency(30, "mpg_us"));
  expect(printed).toContain(t("fuel.summary.average"));
});

test("at most three recent fills are shown, with a way to see the rest", async () => {
  for (const odo of [1000, 1300, 1600, 1900, 2200]) fill(odo, 10);
  const tree = render();
  expect(texts(tree).filter((s) => s.includes("gal"))).toHaveLength(3);

  await press(tree, t("fuel.seeAll"));
  expect(navigated).toEqual(["/vehicle/v1/fuel"]);
});

test("the fuel section is separate from the service history", () => {
  // Interleaved, this is forty fill-ups with an oil change buried among them,
  // and the service history is the thing the app exists for.
  addRecord({
    vehicle_id: "v1",
    service_type: "Oil Change",
    performed_at: "2026-02-01T12:00:00.000Z",
    odometer: 900,
  });
  fill(1200, 12);
  const printed = texts(render());
  expect(printed).toContain(t("fuel.title"));

  // Fills above the history heading, the oil change below it, and no fill
  // (a row carrying a volume) among the history.
  const history = printed.lastIndexOf(t("vehicle.history")) // the legend, not the History tab above it;
  expect(history).toBeGreaterThan(-1);
  expect(printed.findIndex((s) => s.includes("gal"))).toBeLessThan(history);
  expect(printed.lastIndexOf("Oil Change")).toBeGreaterThan(history);
  expect(printed.slice(history).some((s) => s.includes("gal"))).toBe(false);
});

test("Log fuel routes to the form, beside Log service", async () => {
  const tree = render();
  expect(() => pressable(tree, t("vehicle.logService"))).not.toThrow();

  await press(tree, t("fuel.log"));
  expect(navigated).toEqual(["/vehicle/v1/fuel/new"]);
});

test("a service that cost nothing prints its price rather than hiding it", () => {
  // A warranty job or a free recall is priced at zero, and the insights total
  // counts it as priced. The row read as unpriced — `cost ?` is false on 0 —
  // so the list and the total disagreed about whether the owner had said.
  addRecord({
    vehicle_id: "v1",
    service_type: "Oil Change",
    performed_at: "2026-02-01T12:00:00.000Z",
    odometer: 900,
    cost: 0,
  });
  fill(1200, 12, { cost: 0 });
  const printed = texts(render());
  const priced = printed.filter((s) => s.includes("$0"));
  expect(priced).toHaveLength(2);
});

test("a reading of zero is a reading, not 'not set'", () => {
  getDb().runSync("UPDATE vehicles SET odometer = 0 WHERE id = 'v1'", []);
  const printed = texts(render());
  expect(printed).not.toContain(t("vehicle.odometer.notSet"));
  expect(printed).toContain("0");
});
