import Database from "better-sqlite3";

jest.mock("../src/db/client", () => {
  const db = new Database(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      withTransactionSync: (fn: () => void) => db.transaction(fn)(),
      runSync: (sql: string, params: unknown[] = []) => db.prepare(sql).run(...params),
      getFirstSync: (sql: string, params: unknown[] = []) => db.prepare(sql).get(...params) ?? null,
      getAllSync: (sql: string, params: unknown[] = []) => db.prepare(sql).all(...params),
    }),
  };
});

import { dataChanged, onDataChanged } from "../src/db/changes";
import { createVehicle, getVehicle, renameVehicle, softDeleteVehicle } from "../src/db/vehicles";
import { addRecord, softDeleteRecord } from "../src/db/records";
import { addFuelEntry, softDeleteFuelEntry, undoDeleteFuelEntry } from "../src/db/fuel";
import { addDocument, softDeleteDocument } from "../src/db/documents";
import { saveInterval } from "../src/db/intervals";
import { markOdometerRead } from "../src/db/checkin";
import { changeDistanceUnit, setDistanceUnit } from "../src/units";

const flush = () => new Promise<void>((resolve) => queueMicrotask(resolve));

let calls = 0;
let stop: () => void;
beforeEach(() => {
  calls = 0;
  stop = onDataChanged(() => (calls += 1));
});
afterEach(() => stop());

test("writes in one tick reach a listener once, after the last of them", async () => {
  const v = createVehicle({ name: "Civic", odometer: 1000 });
  addRecord({ vehicle_id: v.id, service_type: "Oil Change", performed_at: "2026-01-01", odometer: 1200 });
  dataChanged();
  expect(calls).toBe(0);
  await flush();
  expect(calls).toBe(1);
});

test("a write in a later tick is a second notification", async () => {
  dataChanged();
  await flush();
  dataChanged();
  await flush();
  expect(calls).toBe(2);
});

test("an unsubscribed listener hears nothing", async () => {
  stop();
  dataChanged();
  await flush();
  expect(calls).toBe(0);
});

test.each([
  ["renaming a vehicle", (id: string) => renameVehicle(id, "Accord")],
  ["deleting a vehicle", (id: string) => softDeleteVehicle(id)],
  [
    "deleting a service",
    (id: string) =>
      softDeleteRecord(addRecord({ vehicle_id: id, service_type: "Oil Change", performed_at: "2026-01-01" }).id),
  ],
  [
    "deleting a fill",
    (id: string) =>
      softDeleteFuelEntry(
        addFuelEntry({ vehicle_id: id, filled_at: "2026-01-01", odometer: 1100, volume: 10, full: true }).id
      ),
  ],
  [
    "undoing a fill delete",
    (id: string) =>
      undoDeleteFuelEntry(
        addFuelEntry({ vehicle_id: id, filled_at: "2026-01-01", odometer: 1100, volume: 10, full: true }).id
      ),
  ],
  ["deleting a document", (id: string) => softDeleteDocument(addDocument(id, { kind: "insurance" }).id)],
  ["saving an interval", () => saveInterval("Oil Change", { months: 3, distance: 3000 })],
  ["answering a check-in", (id: string) => markOdometerRead(id)],
])("%s is a data change", async (_name, write) => {
  const v = createVehicle({ name: "Civic", odometer: 1000 });
  await flush();
  calls = 0;
  write(v.id);
  await flush();
  expect(calls).toBe(1);
});

test("switching the unit converts every reading and is one data change", async () => {
  setDistanceUnit("mi");
  const v = createVehicle({ name: "Civic", odometer: 1000 });
  addFuelEntry({ vehicle_id: v.id, filled_at: "2026-01-01", odometer: 1000, volume: 10, full: true });
  await flush();
  calls = 0;
  changeDistanceUnit("km");
  await flush();
  expect(calls).toBe(1);
  expect(getVehicle(v.id)?.odometer).toBe(1609);
  expect(getVehicle(v.id)?.odometer_dash).toBe(1609);
});
