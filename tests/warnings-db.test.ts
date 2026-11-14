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

const mockDeleted: string[] = [];
jest.mock("../src/warnings/photos", () => ({ deleteWarningPhoto: (n: string) => mockDeleted.push(n) }));

import { getDb } from "../src/db/client";
import {
  allOpenWarningsWithReminders,
  openWarnings,
  recordWarning,
  resolveWarning,
  setRemind,
} from "../src/db/warnings";
import { softDeleteVehicle } from "../src/db/vehicles";

const T0 = new Date(2026, 10, 10, 15, 0);
const T1 = new Date(2026, 10, 12, 8, 0);

beforeEach(() => {
  mockDeleted.length = 0;
  getDb().runSync("DELETE FROM warning_lights", []);
  getDb().runSync("DELETE FROM vehicles", []);
  for (const [id, name] of [["v1", "Civic"], ["v2", "Golf"]]) {
    getDb().runSync("INSERT INTO vehicles (id, name, created_at) VALUES (?, ?, ?)", [id, name, T0.toISOString()]);
  }
});

test("migration 13 creates warning_lights", () => {
  const cols = getDb().getAllSync<{ name: string }>("PRAGMA table_info(warning_lights)", []).map((c) => c.name);
  expect(cols).toEqual(
    expect.arrayContaining(["id", "vehicle_id", "symbol", "severity", "flashing", "colour", "photo", "found_at", "due_at", "remind", "resolved_at", "resolved_how", "created_at"]),
  );
});

test("record then list, most urgent first", () => {
  recordWarning("v1", { symbol: "tpms", severity: "soon", remind: true }, T0);
  recordWarning("v1", { symbol: "oil_pressure", severity: "stop", photo: "a.jpg", remind: true }, T0);
  const list = openWarnings("v1");
  expect(list.map((w) => w.symbol)).toEqual(["oil_pressure", "tpms"]);
  expect(list[0]).toMatchObject({ severity: "stop", photo: "a.jpg", remind: 1, due_at: new Date(2026, 10, 10, 23, 59).toISOString() });
});

test("same symbol twice -> one open item, severity escalates, earliest due kept, newest photo", () => {
  const first = recordWarning("v1", { symbol: "check_engine", severity: "soon", flashing: "no", photo: "old.jpg", remind: true }, T0);
  const second = recordWarning("v1", { symbol: "check_engine", severity: "stop", flashing: "yes", photo: "new.jpg", remind: true }, T1);
  const list = openWarnings("v1");
  expect(list).toHaveLength(1);
  expect(second.id).toBe(first.id);
  // soon from T0 is due 17 Nov 09:00, stop from T1 is due 12 Nov 23:59: the earlier wins
  expect(list[0]).toMatchObject({ severity: "stop", flashing: "yes", photo: "new.jpg", due_at: new Date(2026, 10, 12, 23, 59).toISOString() });
  // and a milder re-scan never lowers it
  recordWarning("v1", { symbol: "check_engine", severity: "soon", flashing: "no", remind: true }, T1);
  expect(openWarnings("v1")[0]).toMatchObject({ severity: "stop", photo: "new.jpg" });
});

test("resolved item is not listed and a new scan opens a fresh one", () => {
  const w = recordWarning("v1", { symbol: "charging", severity: "stop", remind: true }, T0);
  resolveWarning(w.id, "fixed", T1);
  expect(openWarnings("v1")).toEqual([]);
  const again = recordWarning("v1", { symbol: "charging", severity: "stop", remind: true }, T1);
  expect(again.id).not.toBe(w.id);
  expect(openWarnings("v1")).toHaveLength(1);
});

test("deleted vehicle -> not in openWarnings nor allOpenWarningsWithReminders", () => {
  recordWarning("v1", { symbol: "charging", severity: "stop", remind: true }, T0);
  recordWarning("v2", { symbol: "tpms", severity: "soon", remind: true }, T0);
  softDeleteVehicle("v1");
  expect(openWarnings("v1")).toEqual([]);
  expect(allOpenWarningsWithReminders().map((w) => [w.symbol, w.vehicle_name])).toEqual([["tpms", "Golf"]]);
});

test("setRemind(false) excludes from reminders", () => {
  const w = recordWarning("v1", { symbol: "charging", severity: "stop", remind: true }, T0);
  setRemind(w.id, false);
  expect(allOpenWarningsWithReminders()).toEqual([]);
  expect(openWarnings("v1")[0].remind).toBe(0);
});

test("info severity can be stored but never has due_at", () => {
  recordWarning("v1", { symbol: "seat_belt", severity: "info", remind: true }, T0);
  expect(openWarnings("v1")[0].due_at).toBeUndefined();
  expect(allOpenWarningsWithReminders()).toEqual([]);
});

test("a photo no open item uses any more is deleted; one still shared is kept", () => {
  // one scan, two lights: both items share the photo
  const a = recordWarning("v1", { symbol: "oil_pressure", severity: "stop", photo: "p1.jpg", remind: true }, T0);
  recordWarning("v1", { symbol: "tpms", severity: "stop", photo: "p1.jpg", remind: true }, T0);
  // a rescan of the oil lamp replaces its photo: p1 is still the tyre item's
  recordWarning("v1", { symbol: "oil_pressure", severity: "stop", photo: "p2.jpg", remind: true }, T1);
  expect(mockDeleted).toEqual([]);
  // fixing the tyre item releases p1
  const tyre = openWarnings("v1").find((w) => w.symbol === "tpms")!;
  resolveWarning(tyre.id, "fixed", T1);
  expect(mockDeleted).toEqual(["p1.jpg"]);
  resolveWarning(a.id, "fixed", T1);
  expect(mockDeleted).toEqual(["p1.jpg", "p2.jpg"]);
});
