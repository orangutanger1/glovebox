import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";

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
  useFocusEffect: (cb: () => void | (() => void)) => {
    const { useEffect } = require("react");
    useEffect(() => cb(), [cb]);
  },
  Stack: { Screen: () => null },
  useLocalSearchParams: () => ({ id: (globalThis as { __vehicleId?: string }).__vehicleId }),
}));

jest.mock("react-native-safe-area-context", () => {
  const { View } = require("react-native");
  const insets = { top: 47, bottom: 34, left: 0, right: 0 };
  return {
    SafeAreaView: View,
    useSafeAreaInsets: () => insets,
  };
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

jest.mock("../src/analytics", () => ({ track: jest.fn() }));

import { Text } from "react-native";
import VehicleRoute from "../app/vehicle/[id]";
import { Mascot } from "../src/mascot/Mascot";
import { LifeBar } from "../src/redesign/ui";
import { markLogged } from "../src/mascot/celebrate";
import { createVehicle, listVehicles } from "../src/db/vehicles";
import { addRecord } from "../src/db/records";
import { getDb } from "../src/db/client";
import { resetDesignCache } from "../src/design/theme";
import { setLanguage } from "../src/i18n";
import { setDistanceUnit } from "../src/units";

const DAY = 86_400_000;
const mounted: TestRenderer.ReactTestRenderer[] = [];

beforeAll(() => {
  setLanguage("en");
  setDistanceUnit("mi");
});
beforeEach(() => {
  navigated.length = 0;
  getDb().runSync("DELETE FROM service_records", []);
  getDb().runSync("DELETE FROM vehicles", []);
  getDb().runSync("DELETE FROM app_state", []);
  resetDesignCache();
});
afterEach(() => {
  act(() => {
    for (const tree of mounted.splice(0)) tree.unmount();
  });
});

function car(odometer?: number): string {
  createVehicle({ name: "Civic", odometer });
  const id = listVehicles()[0].id;
  (globalThis as { __vehicleId?: string }).__vehicleId = id;
  addRecord({ vehicle_id: id, service_type: "Oil Change", performed_at: new Date(Date.now() - 365 * DAY).toISOString(), ...(odometer !== undefined ? { odometer: 94_265 } : {}) });
  return id;
}
function render(): TestRenderer.ReactTestRenderer {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(VehicleRoute) as ReactElement);
  });
  mounted.push(tree);
  return tree;
}
const texts = (tree: TestRenderer.ReactTestRenderer) =>
  tree.root.findAllByType(Text).map((n) => [n.props.children].flat().filter((k) => typeof k === "string" || typeof k === "number").join(""));
function tab(tree: TestRenderer.ReactTestRenderer, label: string) {
  const node = tree.root.find((n) => n.props.accessibilityRole === "tab" && typeof n.props.onPress === "function" && texts({ root: n } as never).includes(label));
  act(() => node.props.onPress());
}

test("Classic opens on To-do with the due oil change, the next-service card and no mascot", () => {
  car(101_475);
  const tree = render();
  const all = texts(tree);
  expect(all).toContain("To-do");
  expect(all).toContain("Care plan");
  expect(all).toContain("History");
  expect(all).toContain("Oil Change");
  expect(all.some((s) => s.startsWith("Last: "))).toBe(true);
  expect(tree.root.findAllByType(Mascot)).toHaveLength(0);
});

test("Care plan: completeness, interval bars and the odometer gap", () => {
  const id = car(undefined);
  const tree = render();
  tab(tree, "Care plan");
  const all = texts(tree);
  expect(all.some((s) => /^Plan \d+% complete$/.test(s))).toBe(true);
  expect(all).toContain("Interval left");
  expect(tree.root.findAllByType(LifeBar).length).toBeGreaterThan(0);
  const gap = tree.root.find((n) => typeof n.props.onPress === "function" && texts({ root: n } as never).includes("Add your odometer to make it more accurate"));
  act(() => gap.props.onPress());
  expect(navigated).toContain(`/checkin?vehicle=${id}&source=plan`);
});

test("History lists the records", () => {
  car(101_475);
  const tree = render();
  tab(tree, "History");
  expect(texts(tree).filter((s) => s === "Oil Change").length).toBeGreaterThan(0);
  expect(texts(tree)).toContain("Delete vehicle");
});

test("the logged moment shows after a log", () => {
  const id = car(101_475);
  markLogged(id, "Oil Change");
  const tree = render();
  expect(texts(tree)).toContain("Oil Change logged.");
});
