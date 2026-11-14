import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { press, texts } from "./screen";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const navigated: string[] = [];
jest.mock("expo-router", () => ({
  useRouter: () => ({
    push: (to: string) => navigated.push(to),
    replace: (to: string) => navigated.push(`replace:${to}`),
    back: () => navigated.push("back"),
    canGoBack: () => true,
  }),
  useFocusEffect: (cb: () => void | (() => void)) => {
    const { useEffect } = require("react");
    useEffect(() => cb(), [cb]);
  },
  Stack: { Screen: () => null },
  useLocalSearchParams: () => ({ id: (globalThis as { __vehicleId?: string }).__vehicleId }),
}));
jest.mock("react-native-safe-area-context", () => {
  const { View } = require("react-native");
  return { SafeAreaView: View, useSafeAreaInsets: () => ({ top: 47, bottom: 34, left: 0, right: 0 }) };
});
jest.mock("../src/db/client", () => {
  const Sqlite = require("better-sqlite3");
  const db = new Sqlite(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      runSync: (sql: string, params: unknown[] = []) => db.prepare(sql).run(...params),
      getFirstSync: (sql: string, params: unknown[] = []) => db.prepare(sql).get(...params) ?? null,
      getAllSync: (sql: string, params: unknown[] = []) => db.prepare(sql).all(...params),
    }),
  };
});
jest.mock("react-native-purchases-ui", () => ({ __esModule: true, default: {} }));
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
  impactAsync: jest.fn(async () => {}),
  ImpactFeedbackStyle: { Light: "light", Heavy: "heavy" },
}));
jest.mock("../src/recalls/RecallsSection", () => ({ RecallsSection: () => null }));
jest.mock("../src/warnings/art", () => ({ SYMBOL_ART: new Proxy({}, { get: () => 1 }) }));
const tracked: [string, Record<string, unknown>][] = [];
jest.mock("../src/analytics", () => ({
  track: (event: string, props: Record<string, unknown>) => tracked.push([event, props]),
  identify: jest.fn(),
}));

import VehicleRoute from "../app/vehicle/[id]";
import { createVehicle, listVehicles } from "../src/db/vehicles";
import { getDb } from "../src/db/client";
import { openWarnings, recordWarning } from "../src/db/warnings";
import { setState } from "../src/db/state";
import { resetDesignCache } from "../src/design/theme";
import { setLanguage } from "../src/i18n";
import { setDistanceUnit } from "../src/units";
import { warningsResolvedBy } from "../src/warnings/resolve";

let vid = "";
beforeAll(() => {
  setLanguage("en");
  setDistanceUnit("mi");
  createVehicle({ name: "Outback", odometer: 50_000 });
  vid = listVehicles()[0].id;
  (globalThis as { __vehicleId?: string }).__vehicleId = vid;
});
beforeEach(() => {
  navigated.length = 0;
  tracked.length = 0;
  getDb().runSync("DELETE FROM warning_lights", []);
});
const mounted: TestRenderer.ReactTestRenderer[] = [];
afterEach(() => {
  act(() => {
    for (const tree of mounted.splice(0)) tree.unmount();
  });
});
afterAll(() => resetDesignCache());

function render(arm: "redesign" | "classic"): TestRenderer.ReactTestRenderer {
  setState("experiment.app_design", arm);
  resetDesignCache();
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(VehicleRoute) as ReactElement);
  });
  mounted.push(tree);
  return tree;
}

describe.each(["classic", "redesign"] as const)("%s arm", (arm) => {
  test("shows the Dashboard light? entry", async () => {
    const tree = render(arm);
    expect(texts(tree)).toContain("Dashboard light?");
    await press(tree, "Dashboard light?");
    expect(navigated).toEqual([`/vehicle/${vid}/warning`]);
  });

  test("an open stop item shows with its badge; Mark fixed removes it", async () => {
    recordWarning(vid, { symbol: "oil_pressure", severity: "stop", remind: true });
    const tree = render(arm);
    const all = texts(tree);
    expect(all).toContain("Oil pressure");
    expect(all).toContain("Get it seen today");
    await press(tree, "Oil pressure");
    await press(tree, "Mark fixed");
    await act(async () => {});
    expect(openWarnings(vid)).toEqual([]);
    expect(texts(tree)).not.toContain("Oil pressure");
    expect(tracked).toContainEqual(["warning_resolved", { symbol: "oil_pressure", how: "fixed" }]);
  });

  test("toggling Remind saves it", async () => {
    recordWarning(vid, { symbol: "tpms", severity: "stop", remind: true });
    const tree = render(arm);
    await press(tree, "Tire pressure");
    const sw = tree.root.findAll((n) => n.props.accessibilityLabel === "Remind me" && typeof n.props.onValueChange === "function")[0];
    act(() => sw.props.onValueChange(false));
    expect(openWarnings(vid)[0].remind).toBe(0);
    expect(tracked).toContainEqual(["warning_remind_changed", { symbol: "tpms", remind: false }]);
  });
});

test("classic: an open item heads the Due list even when nothing else is due", () => {
  recordWarning(vid, { symbol: "charging", severity: "stop", remind: true });
  const all = texts(render("classic"));
  const legend = all.indexOf("Due now");
  expect(legend).toBeGreaterThanOrEqual(0);
  expect(all.indexOf("Battery / charging")).toBeGreaterThan(legend);
});

test("service-to-light mapping", () => {
  const w = (symbol: string) => ({ symbol }) as never;
  const open = [w("brake_system"), w("tpms"), w("service_wrench"), w("seat_belt")];
  expect(warningsResolvedBy("Brake Inspection", open).map((x: { symbol: string }) => x.symbol)).toEqual(["brake_system", "service_wrench"]);
  expect(warningsResolvedBy("Wiper Blades", open).map((x: { symbol: string }) => x.symbol)).toEqual(["service_wrench"]);
});
