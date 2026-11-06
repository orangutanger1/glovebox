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

// Every call into iOS yields a tick, the way the bridge does: it is the
// interleaving between two rebuilds that the test is about, and a mock that
// answers synchronously cannot interleave.
const tick = () => new Promise((resolve) => setTimeout(resolve, 1));
const held: { content: { title: string; data?: Record<string, unknown> } }[] = [];
/** The services the week-ahead heads-ups cover, one entry per service: each
 *  car also gets one odometer check-in, which carries `kind` instead, and
 *  same-day services share a banner. */
const services = () =>
  held
    .filter((h) => h.content.data?.alert === "soon")
    .flatMap((h) => h.content.data?.serviceTypes as string[]);
const checkins = () => held.filter((h) => h.content.data?.kind === "checkin");
jest.mock("expo-notifications", () => ({
  setNotificationHandler: jest.fn(),
  getPermissionsAsync: jest.fn(async () => ({ status: "granted", canAskAgain: false })),
  cancelAllScheduledNotificationsAsync: jest.fn(async () => {
    await tick();
    held.length = 0;
  }),
  scheduleNotificationAsync: jest.fn(async (request: never) => {
    await tick();
    held.push(request);
    return "id";
  }),
  cancelScheduledNotificationAsync: jest.fn(async () => {}),
  getAllScheduledNotificationsAsync: jest.fn(async () => held),
  SchedulableTriggerInputTypes: { DATE: "date" },
}));

import { getDb } from "../src/db/client";
import { rescheduleAll } from "../src/notify";
import { completeOnboarding } from "../src/onboarding";
import { createVehicle } from "../src/db/vehicles";
import { addRecord } from "../src/db/records";

const TYPES = ["Oil Change", "Tire Rotation", "Brake Inspection", "Air Filter"];

beforeEach(() => {
  held.length = 0;
  getDb().runSync("DELETE FROM service_records", []);
  getDb().runSync("DELETE FROM documents", []);
  getDb().runSync("DELETE FROM vehicles", []);
  completeOnboarding();
  const v = createVehicle({ name: "Civic" });
  for (const type of TYPES) {
    addRecord({ vehicle_id: v.id, service_type: type, performed_at: new Date().toISOString() });
  }
});

test("a rebuild holds one heads-up per dated service", async () => {
  await rescheduleAll();
  expect(services()).toHaveLength(TYPES.length);
  expect(checkins()).toHaveLength(1);
});

test("two rebuilds started together still leave one copy of each reminder", async () => {
  // Rebuilds start without waiting on each other — a delete and a Back and
  // another delete, Settings mounting while its row is tapped. Two runs
  // interleaved as clear, clear, schedule, schedule, and iOS ended up holding
  // every reminder twice.
  await Promise.all([rescheduleAll(), rescheduleAll()]);
  const sent = held.map((h) => `${h.content.title}@${h.content.data?.dueAt}`).sort();
  expect(sent).toEqual([...new Set(sent)]);
  expect(services()).toHaveLength(TYPES.length);
  expect(checkins()).toHaveLength(1);
});

test("a rebuild that fails does not stop the next one", async () => {
  const Notifications = jest.requireMock("expo-notifications");
  Notifications.cancelAllScheduledNotificationsAsync.mockRejectedValueOnce(new Error("bridge"));
  await expect(rescheduleAll()).rejects.toThrow("bridge");
  await rescheduleAll();
  expect(services()).toHaveLength(TYPES.length);
});

test("a dated document gets its expiry reminders, and a tap opens it", async () => {
  const { addDocument } = jest.requireActual("../src/db/documents");
  const vehicleId = getDb().getFirstSync<{ id: string }>("SELECT id FROM vehicles", [])!.id;
  const expires = new Date();
  expires.setDate(expires.getDate() + 90);
  const doc = addDocument(vehicleId, { kind: "insurance", expires_at: expires.toISOString() });
  await rescheduleAll();
  const alerts = held.filter((h) => h.content.data?.kind === "document");
  expect(alerts.map((a) => a.content.data?.daysLeft)).toEqual([30, 7]);
  expect(alerts[0].content.data?.url).toBe(`/vehicle/${vehicleId}/document?doc=${doc.id}`);
  expect(services()).toHaveLength(TYPES.length);
});

test("same-day services share one banner, which opens the car", async () => {
  await rescheduleAll();
  const vehicleId = getDb().getFirstSync<{ id: string }>("SELECT id FROM vehicles", [])!.id;
  const soon = held.filter((h) => h.content.data?.alert === "soon");
  // Oil change and tire rotation are both six months; brakes and air filter twelve.
  expect(soon.map((h) => (h.content.data?.serviceTypes as string[]).length)).toEqual([2, 2]);
  expect(soon[0].content.title).toBe("2 services due soon");
  expect(soon[0].content.data?.url).toBe(`/vehicle/${vehicleId}`);
});

test("a back-dated catch-up answer gets an overdue reminder, not silence", async () => {
  getDb().runSync("DELETE FROM service_records", []);
  const vehicleId = getDb().getFirstSync<{ id: string }>("SELECT id FROM vehicles", [])!.id;
  const performed = new Date();
  performed.setDate(performed.getDate() - 400);
  addRecord({ vehicle_id: vehicleId, service_type: "Oil Change", performed_at: performed.toISOString() });
  await rescheduleAll();
  const overdue = held.filter((h) => h.content.data?.alert === "overdue");
  expect(overdue).toHaveLength(3);
  expect(overdue[0].content.title).toBe("Oil Change is overdue");
  const first = new Date(overdue[0].content.data?.dueAt as string).getTime();
  expect(first - Date.now()).toBeLessThan(2 * 86400000);
});

test("an unfinished setup gets no service banner in its first week", async () => {
  const { resetOnboarding } = jest.requireActual("../src/onboarding");
  resetOnboarding?.();
  getDb().runSync("DELETE FROM service_records", []);
  const vehicleId = getDb().getFirstSync<{ id: string }>("SELECT id FROM vehicles", [])!.id;
  const performed = new Date();
  performed.setDate(performed.getDate() - 400);
  addRecord({ vehicle_id: vehicleId, service_type: "Oil Change", performed_at: performed.toISOString() });
  await rescheduleAll();
  const overdue = held.filter((h) => h.content.data?.alert === "overdue");
  for (const h of overdue) {
    expect(new Date(h.content.data?.dueAt as string).getTime() - Date.now()).toBeGreaterThan(8 * 86400000);
  }
});

test("the resume nudges count against the queue, so iOS's 64 are never exceeded", async () => {
  const { resetOnboarding } = jest.requireActual("../src/onboarding");
  const { MAX_SCHEDULED } = jest.requireActual("../src/notify/select");
  const { RESUME_NUDGE_IDS } = jest.requireActual("../src/onboarding/nudges");
  resetOnboarding?.();
  for (let i = 0; i < 20; i++) {
    const v = createVehicle({ name: `Car ${i}` });
    for (const type of TYPES) {
      addRecord({ vehicle_id: v.id, service_type: type, performed_at: new Date().toISOString() });
    }
  }
  await rescheduleAll();
  const nudges = held.filter((h) => RESUME_NUDGE_IDS.includes((h as { identifier?: string }).identifier));
  expect(nudges.length).toBeGreaterThan(0);
  expect(held.length).toBeLessThanOrEqual(MAX_SCHEDULED);
});
