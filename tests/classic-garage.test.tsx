import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { Text } from "react-native";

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

jest.mock("../src/analytics", () => ({ track: jest.fn() }));

import { ActionSheetIOS, Platform } from "react-native";
import Home from "../app/index";
import { CheckButton } from "../src/redesign/ui";
import { Mascot } from "../src/mascot/Mascot";
import { createVehicle, listVehicles } from "../src/db/vehicles";
import { addRecord } from "../src/db/records";
import { getDb } from "../src/db/client";
import { resetDesignCache } from "../src/design/theme";
import { pickVehicleToLog } from "../src/vehicles/logPicker";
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

function render(): TestRenderer.ReactTestRenderer {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(Home) as ReactElement);
  });
  mounted.push(tree);
  return tree;
}
const texts = (tree: TestRenderer.ReactTestRenderer) =>
  tree.root.findAllByType(Text).map((n) => [n.props.children].flat().filter((k) => typeof k === "string" || typeof k === "number").join(""));

function overdueCivic(): string {
  createVehicle({ name: "Civic", odometer: 101_475 });
  const id = listVehicles().find((v) => v.name === "Civic")!.id;
  addRecord({ vehicle_id: id, service_type: "Oil Change", performed_at: new Date(Date.now() - 365 * DAY).toISOString(), odometer: 94_265 });
  return id;
}

test("one car with an overdue oil change: status, Next up, Today with a check that logs it", () => {
  const id = overdueCivic();
  const tree = render();
  const all = texts(tree);
  expect(all.some((s) => s.includes("overdue"))).toBe(true);
  expect(all).toContain("Next up");
  expect(all).toContain("Today's tasks");
  expect(all.some((s) => s.startsWith("Oil Change"))).toBe(true);
  const check = tree.root.findAllByType(CheckButton).find((c) => c.props.label === "Log Oil Change as done")!;
  act(() => check.props.onPress());
  expect(navigated).toContain(`/vehicle/${id}/log?type=Oil%20Change`);
  expect(tree.root.findAllByType(Mascot)).toHaveLength(0);
});

test("two cars, one never logged: Today rows name their car and the status isn't 'nothing logged'", () => {
  overdueCivic();
  createVehicle({ name: "Outback", odometer: 40_000 });
  const tree = render();
  const all = texts(tree);
  expect(all.some((s) => s.startsWith("Civic · "))).toBe(true);
  expect(all).not.toContain("Log your first service to start your schedule.");
});

test("two cars: the log button asks which car", () => {
  overdueCivic();
  createVehicle({ name: "Outback", odometer: 40_000 });
  const sheet = jest.spyOn(ActionSheetIOS, "showActionSheetWithOptions").mockImplementation(() => {});
  const prev = Platform.OS;
  (Platform as { OS: string }).OS = "ios";
  try {
    const tree = render();
    const button = tree.root.find((n) => n.props.label === "Log a service" && typeof n.props.onPress === "function");
    act(() => button.props.onPress());
    expect(sheet).toHaveBeenCalledTimes(1);
    expect(sheet.mock.calls[0][0].options).toEqual(expect.arrayContaining(["Civic", "Outback"]));
  } finally {
    (Platform as { OS: string }).OS = prev;
    sheet.mockRestore();
  }
});

test("an empty garage shows none of the new sections", () => {
  const tree = render();
  const all = texts(tree);
  expect(all).not.toContain("Next up");
  expect(all).not.toContain("Today's tasks");
  expect(all).not.toContain("Upcoming");
});

describe("pickVehicleToLog", () => {
  const car = (id: string) => ({ id, name: id }) as never;
  test("no car adds one", () => {
    const pick = jest.fn();
    const none = jest.fn();
    pickVehicleToLog([], pick, none);
    expect(none).toHaveBeenCalled();
    expect(pick).not.toHaveBeenCalled();
  });
  test("one car goes straight to it", () => {
    const pick = jest.fn();
    pickVehicleToLog([car("a")], pick, jest.fn());
    expect(pick).toHaveBeenCalledWith("a");
  });
  test("several cars ask, and the answer picks", () => {
    const sheet = jest.spyOn(ActionSheetIOS, "showActionSheetWithOptions").mockImplementation((_o, cb) => cb(1));
    const prev = Platform.OS;
    (Platform as { OS: string }).OS = "ios";
    const pick = jest.fn();
    try {
      pickVehicleToLog([car("a"), car("b")], pick, jest.fn());
      expect(pick).toHaveBeenCalledWith("b");
    } finally {
      (Platform as { OS: string }).OS = prev;
      sheet.mockRestore();
    }
  });
});

test("the car cards come before Upcoming, so a full garage still opens on its cars", () => {
  const id = overdueCivic();
  addRecord({ vehicle_id: id, service_type: "Wiper Blades", performed_at: new Date(Date.now() - 100 * DAY).toISOString() });
  const all = texts(render());
  const upcoming = all.indexOf("Upcoming");
  expect(upcoming).toBeGreaterThan(-1);
  expect(all.indexOf("Civic")).toBeGreaterThan(-1);
  expect(all.indexOf("Civic")).toBeLessThan(upcoming);
});
