import {
  LEAD_DAYS,
  OVERDUE_REPEATS,
  effectiveDueAt,
  groupAlerts,
  serviceAlerts,
  type ServiceDue,
} from "../src/notify/plan";
import { DUE_HOUR } from "../src/schedule";

const DAY = 86400000;
const NOW = new Date(2026, 9, 25, 15, 0, 0).getTime();

function service(over: Partial<ServiceDue> = {}): ServiceDue {
  return {
    vehicleId: "v1",
    vehicleName: "Civic",
    serviceType: "Oil Change",
    dueAt: new Date(2026, 11, 1, DUE_HOUR).toISOString(),
    lastPerformedAt: new Date(2026, 5, 1, 12).toISOString(),
    filedAt: new Date(2026, 5, 1, 12).toISOString(),
    ...over,
  };
}

test("a due date ahead gets a heads-up a week before it, at the due hour", () => {
  const [soon] = serviceAlerts(service(), NOW);
  expect(soon.kind).toBe("soon");
  expect(new Date(soon.at)).toEqual(new Date(2026, 11, 1 - LEAD_DAYS, DUE_HOUR));
});

test("then up to three overdue reminders a month apart, and nothing after", () => {
  const alerts = serviceAlerts(service(), NOW);
  const overdue = alerts.filter((a) => a.kind === "overdue");
  expect(overdue).toHaveLength(OVERDUE_REPEATS);
  const gaps = overdue.slice(1).map((a, i) => Math.round((new Date(a.at).getTime() - new Date(overdue[i].at).getTime()) / DAY));
  expect(gaps).toEqual([30, 30]);
  expect(new Date(overdue[0].at).getTime()).toBeGreaterThan(new Date(service().dueAt!).getTime());
});

test("past reminders drop out, so a rebuild keeps only what is still to come", () => {
  const later = new Date(2026, 11, 15).getTime();
  const alerts = serviceAlerts(service(), later);
  expect(alerts.every((a) => a.kind === "overdue")).toBe(true);
  expect(alerts).toHaveLength(OVERDUE_REPEATS);
});

test("a back-dated answer is overdue from the next morning, not silent", () => {
  // "Over a year ago" on the catch-up: filed today, performed 400 days back.
  const filed = new Date(2026, 9, 25, 8, 55).toISOString();
  const alerts = serviceAlerts(
    service({
      dueAt: new Date(2026, 2, 20, DUE_HOUR).toISOString(),
      lastPerformedAt: new Date(2025, 8, 20, 12).toISOString(),
      filedAt: filed,
    }),
    new Date(filed).getTime(),
  );
  expect(alerts.map((a) => a.kind)).toEqual(["overdue", "overdue", "overdue"]);
  // Twelve hours to settle: not 9:00 the same morning, five minutes on.
  expect(new Date(alerts[0].at)).toEqual(new Date(2026, 9, 26, DUE_HOUR));
});

test("filed inside the lead week, the heads-up comes once it settles", () => {
  const filed = new Date(2026, 10, 28, 20).toISOString();
  const [soon] = serviceAlerts(service({ filedAt: filed }), new Date(filed).getTime());
  expect(soon.kind).toBe("soon");
  expect(new Date(soon.at)).toEqual(new Date(2026, 10, 29, DUE_HOUR));
});

describe("distance", () => {
  const odometer = { reading: 40000, readAt: new Date(2026, 9, 25, 12).toISOString(), perYear: 18000 };

  test("a distance due point that comes first sets the date", () => {
    // 3,000 more at 18,000 a year is about two months, ahead of December.
    const due = effectiveDueAt(
      service({ dueAt: new Date(2027, 3, 1, DUE_HOUR).toISOString(), dueOdometer: 43000 }),
      odometer,
    )!;
    const days = (new Date(due).getTime() - new Date(odometer.readAt).getTime()) / DAY;
    expect(Math.round(days / 7)).toBe(9);
  });

  test("the month date still wins when it is sooner", () => {
    const due = effectiveDueAt(service({ dueOdometer: 90000 }), odometer);
    expect(due).toBe(service().dueAt);
  });

  test("a distance-only interval notifies once there is a reading", () => {
    expect(serviceAlerts(service({ dueAt: undefined, dueOdometer: 43000 }), NOW)).toEqual([]);
    expect(serviceAlerts(service({ dueAt: undefined, dueOdometer: 43000 }), NOW, odometer).length).toBeGreaterThan(0);
  });
});

test("one car's services on one day share a banner; another car's do not", () => {
  const oil = serviceAlerts(service(), NOW)[0];
  const tires = serviceAlerts(service({ serviceType: "Tire Rotation" }), NOW)[0];
  const other = serviceAlerts(service({ vehicleId: "v2", vehicleName: "Golf" }), NOW)[0];
  const groups = groupAlerts([oil, tires, other]);
  expect(groups.map((g) => g.alerts.length).sort()).toEqual([1, 2]);
});

test("soon and overdue on the same day stay separate banners", () => {
  const soon = serviceAlerts(service(), NOW)[0];
  const overdue = { ...soon, serviceType: "Wiper Blades", kind: "overdue" as const };
  expect(groupAlerts([soon, overdue])).toHaveLength(2);
});
