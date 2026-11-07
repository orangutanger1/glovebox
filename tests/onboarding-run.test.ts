import Database from "better-sqlite3";

/**
 * A walk through the whole flow's data path.
 *
 * The screens are JSX over these calls and nothing else: the vehicle question
 * runs `createVehicle`, the odometer question runs `setOdometerReading`, the
 * service question writes a record, the two attitude questions write answers,
 * and every screen after them renders `readFindings()`. Driving those in order
 * against a real SQLite file is the closest thing to launching the app that
 * runs in Node, and it is the test that would have caught each of the three
 * ways the old flow wrote the wrong car.
 */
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

import { getVehicle, setOdometerReading } from "../src/db/vehicles";
import { listRecords } from "../src/db/records";
import { getDb } from "../src/db/client";
import {
  getAnswers,
  getOnboardingVehicleId,
  setAnswers,
  resetOnboarding,
} from "../src/onboarding";
import { answerService, answerVehicle } from "../src/onboarding/answer";
import { readFindings } from "../src/onboarding/findings";
import { vehicleDisplayName } from "../src/format";
import { setLanguage } from "../src/i18n";
import { getDistanceUnit } from "../src/units";

/**
 * A fresh install with no stored unit reads as miles — the unit every install
 * from before the setting existed collected its numbers in. The whole walk
 * below is therefore a mile walk, and it says so once here rather than
 * hard-coding "mi" at each call.
 */
const UNIT = "mi";

// The vehicle fallback is catalog copy.
beforeAll(() => setLanguage("en"));

/** The vehicle question, answered with a Civic of the given year. */
function car(name: string, year: number) {
  answerVehicle({ name, year, make: "Honda", model: "Civic" }, null);
}

function walkTheQuiz() {
  car("2019 Honda Civic", 2019);
  setOdometerReading(getOnboardingVehicleId()!, 84210);
  setAnswers({ drive: "high" });
  answerService("Oil Change", "6 months ago");
  setAnswers({ tracking: "memory" });
  setAnswers({ worries: ["bills", "resale"] });
}

beforeEach(() => {
  resetOnboarding();
});

test("the quiz produces a plan built from the answers, not from defaults", () => {
  walkTheQuiz();
  const { vehicle, vehicleName, plan, answers } = readFindings();

  expect(vehicle?.odometer).toBe(84210);
  expect(vehicleName).toBe("2019 Honda Civic");
  expect(answers).toEqual({
    drive: "high",
    tracking: "memory",
    worries: ["bills", "resale"],
    service: "Oil Change",
    serviceWhen: "6 months ago",
  });

  // The flow ran in miles, and the plan says so rather than leaving the caller
  // to guess which table its numbers came out of.
  expect(getDistanceUnit()).toBe(UNIT);
  expect(plan.unit).toBe(UNIT);
  expect(plan.distancePerYear).toBe(12500);
  expect(plan.projectedOdometer).toBe(96710);
  // One service logged, and it was logged six months and ~6,000 miles ago against a
  // 5,000-mile interval, so it is the overdue one.
  expect(plan.logged).toBe(1);
  expect(plan.items[0]).toMatchObject({ type: "Oil Change", status: "due", logged: true });
});

test("stepping back and correcting an answer edits the car instead of adding one", () => {
  walkTheQuiz();
  const first = getOnboardingVehicleId();

  car("2018 Honda Civic", 2018);
  answerService("Oil Change", "Last month");

  expect(getOnboardingVehicleId()).toBe(first);
  const after = readFindings();
  expect(after.vehicleName).toBe("2018 Honda Civic");
  expect(after.vehicle?.odometer).toBe(84210);
  // The corrected answer replaced the record rather than stacking a second one.
  expect(listRecords(first!).filter((r) => r.service_type === "Oil Change")).toHaveLength(1);
  expect(after.plan.items.find((i) => i.type === "Oil Change")?.status).toBe("ok");
});

test("a body style survives stepping back to the car and forward again", () => {
  // The body step writes a column the vehicle screen's own save does not own.
  // A save that cleared it would lose the answer silently, and only on the
  // path where the user corrected a typo.
  car("2019 Honda Civic", 2019);
  const id = getOnboardingVehicleId()!;
  getDb().runSync("UPDATE vehicles SET body_style = ? WHERE id = ?", ["pickup", id]);

  car("2018 Honda Civic", 2018);

  expect(getVehicle(id)?.body_style).toBe("pickup");
  expect(getVehicle(id)?.name).toBe("2018 Honda Civic");
});

test("a changed attitude answer does not blank the ones around it", () => {
  walkTheQuiz();
  setAnswers({ tracking: "spreadsheet" });
  expect(getAnswers()).toEqual({
    drive: "high",
    tracking: "spreadsheet",
    worries: ["bills", "resale"],
    service: "Oil Change",
    serviceWhen: "6 months ago",
  });
});

test("a replay starts from nothing and does not inherit the last run's car", () => {
  walkTheQuiz();
  resetOnboarding();

  expect(getOnboardingVehicleId()).toBeNull();
  expect(getAnswers()).toEqual({});

  const { vehicle, vehicleName, plan } = readFindings();
  expect(vehicle).toBeNull();
  expect(vehicleName).toBe("car");
  // No car, no history: every interval is unproven.
  expect(plan.logged).toBe(0);
  expect(plan.dueNow).toBe(plan.items.length);
});

test("a vehicle deleted between launches leaves the findings screens standing", () => {
  walkTheQuiz();
  const { getDb } = jest.requireMock("../src/db/client") as { getDb: () => { runSync: (sql: string, p?: unknown[]) => void } };
  getDb().runSync("UPDATE vehicles SET deleted_at = ? WHERE id = ?", [
    new Date().toISOString(),
    getOnboardingVehicleId(),
  ]);

  const { vehicle, plan } = readFindings();
  expect(vehicle).toBeNull();
  expect(plan.odometer).toBeUndefined();
  expect(plan.items.every((i) => !i.logged)).toBe(true);
});

test("a mistyped odometer can be corrected downwards", () => {
  walkTheQuiz();
  // The high-water guard belongs on mileage that arrives attached to a service.
  // This field is the dash reading itself, and stepping back to fix an extra
  // digit has to actually change it.
  setOdometerReading(getOnboardingVehicleId()!, 8421);
  expect(readFindings().vehicle?.odometer).toBe(8421);
});

test("changing which service was logged does not leave the first one behind", () => {
  walkTheQuiz();
  answerService("Air Filter", "Last month");

  const records = listRecords(getOnboardingVehicleId()!);
  expect(records.map((r) => r.service_type)).toEqual(["Air Filter"]);
  const { plan } = readFindings();
  expect(plan.logged).toBe(1);
  expect(plan.items.find((i) => i.type === "Oil Change")?.logged).toBe(false);
});

test("answering \"not sure\" takes back a date already given", () => {
  walkTheQuiz();
  answerService("Oil Change", "Not sure");

  expect(listRecords(getOnboardingVehicleId()!)).toHaveLength(0);
  expect(readFindings().plan.logged).toBe(0);
});

test("a service is filed at the mileage the car was showing when it happened", () => {
  car("2019 Honda Civic", 2019);
  setOdometerReading(getOnboardingVehicleId()!, 84210);
  setAnswers({ drive: "high" });
  answerService("Oil Change", "6 months ago");

  // 12,500 mi a year for half a year is ~6,164 miles ago, so the oil change
  // was done around 78,046 and the next one falls due 5,000 miles after that,
  // which is behind today's reading. Filing it at 84,210 instead claimed the
  // car had not moved since and put the next change 5,000 miles from today.
  const [record] = listRecords(getOnboardingVehicleId()!);
  expect(record.odometer).toBe(78046);
  // Noon local, the same as every other date this app writes.
  expect(new Date(record.performed_at).getHours()).toBe(12);

  const oil = readFindings().plan.items.find((i) => i.type === "Oil Change")!;
  expect(oil.dueOdometer).toBe(83046);
  expect(oil.status).toBe("due");
});

test("taking back a 'Just now' answer leaves the typed reading on the dash", () => {
  car("2019 Honda Civic", 2019);
  setOdometerReading(getOnboardingVehicleId()!, 84210);
  setAnswers({ drive: "high" });
  // "Just now" files the service at today's reading exactly — a row that
  // equals the mark without having raised it. Stepping back and answering
  // again deletes that row, and the dash reading has to survive the delete.
  answerService("Oil Change", "Just now");
  answerService("Oil Change", "6 months ago");
  expect(getVehicle(getOnboardingVehicleId()!)?.odometer).toBe(84210);
  answerService("Oil Change", "Not sure");
  expect(getVehicle(getOnboardingVehicleId()!)?.odometer).toBe(84210);
});

test("a car with no model is still a car with a name", () => {
  // A year and a make tapped, the model left alone. The model is optional:
  // nothing but the name reads it, and the name is a car without it.
  const parts = { year: 2019, make: "Toyota" };
  answerVehicle({ name: vehicleDisplayName(parts), ...parts }, null);
  setOdometerReading(getOnboardingVehicleId()!, 84210);
  setAnswers({ drive: "high", tracking: "memory" });

  const { vehicle, vehicleName, plan } = readFindings();
  expect(vehicle?.model).toBeUndefined();
  // Not the "My car" fallback, and not a name with a hole in it.
  expect(vehicleName).toBe("2019 Toyota");
  expect(plan.items.length).toBeGreaterThan(0);
});

test("picking no worries reads as no preference", () => {
  walkTheQuiz();
  // An empty list reads back as "not answered", which is what it means.
  setAnswers({ worries: [] });

  const { answers } = readFindings();
  expect(answers.worries).toBeUndefined();
});
