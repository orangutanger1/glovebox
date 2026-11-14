import Database from "better-sqlite3";

jest.mock("../src/db/client", () => {
  const db = new Database(":memory:");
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

const held: { content: { title: string; body: string; data?: Record<string, unknown> } }[] = [];
let permission = "granted";
jest.mock("expo-notifications", () => ({
  setNotificationHandler: jest.fn(),
  getPermissionsAsync: jest.fn(async () => ({ status: permission, canAskAgain: false })),
  cancelAllScheduledNotificationsAsync: jest.fn(async () => {
    held.length = 0;
  }),
  scheduleNotificationAsync: jest.fn(async (request: never) => {
    held.push(request);
    return "id";
  }),
  cancelScheduledNotificationAsync: jest.fn(async () => {}),
  getAllScheduledNotificationsAsync: jest.fn(async () => held),
  SchedulableTriggerInputTypes: { DATE: "date" },
}));

import { getDb } from "../src/db/client";
import { warningAlertTimes, MAX_WARNING_SLOTS } from "../src/notify/warnings";
import { collectWarningAlerts } from "../src/notify/collect";
import { rescheduleAll } from "../src/notify";
import { recordWarning, resolveWarning, setRemind } from "../src/db/warnings";
import { createVehicle, softDeleteVehicle } from "../src/db/vehicles";
import { addDocument } from "../src/db/documents";
import { completeOnboarding } from "../src/onboarding";
import { setLanguage } from "../src/i18n";

const local = (y: number, m: number, d: number, h = 9, min = 0) => new Date(y, m - 1, d, h, min).toISOString();

describe("warningAlertTimes", () => {
  test("stop: next morning 09:00, then every 2 days", () => {
    const found = local(2026, 11, 10, 15);
    expect(warningAlertTimes({ severity: "stop", found_at: found }, new Date(found).getTime())).toEqual([
      local(2026, 11, 11),
      local(2026, 11, 13),
      local(2026, 11, 15),
    ]);
  });
  test("soon: the due date 09:00, then weekly", () => {
    const found = local(2026, 11, 10, 15);
    expect(
      warningAlertTimes({ severity: "soon", found_at: found, due_at: local(2026, 11, 17) }, new Date(found).getTime()),
    ).toEqual([local(2026, 11, 17), local(2026, 11, 24), local(2026, 12, 1)]);
  });
  test("past times are dropped; the series carries on", () => {
    const found = local(2026, 11, 10, 15);
    const now = new Date(local(2026, 11, 12, 12)).getTime();
    expect(warningAlertTimes({ severity: "stop", found_at: found }, now)).toEqual([
      local(2026, 11, 13),
      local(2026, 11, 15),
      local(2026, 11, 17),
    ]);
  });
  test("across the US DST change 09:00 stays 09:00 local", () => {
    const found = local(2026, 10, 30, 15);
    const times = warningAlertTimes({ severity: "stop", found_at: found }, new Date(found).getTime());
    expect(times.map((s) => new Date(s).getHours())).toEqual([9, 9, 9]);
    expect(times).toEqual([local(2026, 10, 31), local(2026, 11, 2), local(2026, 11, 4)]);
  });
  test("info: nothing", () => {
    expect(warningAlertTimes({ severity: "info", found_at: local(2026, 11, 10) }, 0)).toEqual([]);
  });
});

describe("collectWarningAlerts and the rebuild", () => {
  let v = "";
  beforeAll(() => setLanguage("en"));
  beforeEach(() => {
    held.length = 0;
    permission = "granted";
    for (const t of ["warning_lights", "service_records", "documents", "vehicles"]) getDb().runSync(`DELETE FROM ${t}`, []);
    completeOnboarding();
    v = createVehicle({ name: "Civic" }).id;
  });

  test("5 open items x 3 -> 8 scheduled, soonest first", () => {
    for (const s of ["oil_pressure", "charging", "coolant_temp", "tpms", "fuel_water"]) {
      recordWarning(v, { symbol: s, severity: "stop", remind: true });
    }
    const alerts = collectWarningAlerts();
    expect(alerts).toHaveLength(MAX_WARNING_SLOTS);
    expect(MAX_WARNING_SLOTS).toBe(8);
    const at = alerts.map((a) => a.at);
    expect([...at].sort()).toEqual(at);
  });

  test("resolved, remind off, or deleted-car items -> none", () => {
    const a = recordWarning(v, { symbol: "oil_pressure", severity: "stop", remind: true });
    const b = recordWarning(v, { symbol: "charging", severity: "stop", remind: true });
    resolveWarning(a.id, "fixed");
    setRemind(b.id, false);
    const other = createVehicle({ name: "Golf" }).id;
    recordWarning(other, { symbol: "tpms", severity: "stop", remind: true });
    softDeleteVehicle(other);
    expect(collectWarningAlerts()).toEqual([]);
  });

  test("rebuild with permission not granted schedules nothing and doesn't throw", async () => {
    permission = "denied";
    recordWarning(v, { symbol: "oil_pressure", severity: "stop", remind: true });
    await expect(rescheduleAll()).resolves.toBeUndefined();
    expect(held).toEqual([]);
  });

  test("warnings are scheduled, and documents still get their slots", async () => {
    recordWarning(v, { symbol: "oil_pressure", severity: "stop", remind: true });
    const year = new Date();
    year.setMonth(year.getMonth() + 3);
    addDocument(v, { kind: "insurance", expires_at: year.toISOString() });
    await rescheduleAll();
    const warn = held.filter((h) => h.content.data?.kind === "warning");
    expect(warn).toHaveLength(3);
    expect(warn[0].content.title).toBe("Civic: Oil pressure");
    expect(warn[0].content.data?.url).toBe(`/vehicle/${v}`);
    expect(held.filter((h) => h.content.data?.kind === "document").length).toBeGreaterThan(0);
  });
});
