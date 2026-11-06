import { DAY_MS, HOUR_MS } from "../time";
import { DUE_HOUR } from "../schedule";

/**
 * When each service reminder fires, and which of them share a banner.
 *
 * Pure, so it can be tested in Node; `./collect` reads the records and
 * `../notify` turns the result into notifications.
 *
 * The old rule was one notification per service, on the day it fell due, and
 * nothing for a due date already past. Three things were wrong with that, and
 * each one landed hardest on the people paying for reminders:
 *
 * - **Overdue was silent.** The catch-up screen files "over a year ago" as 400
 *   days back, so every six- and twelve-month service a new buyer answered for
 *   was already past due, and was dropped. The owner who subscribed because
 *   the car was behind heard nothing about the car being behind. Overdue now
 *   gets a reminder the next morning, then one a month, three in all.
 * - **No warning.** "Oil change is due" on the day leaves no time to book a
 *   shop. The reminder now comes a week ahead, which is the notice a garage
 *   appointment actually needs; the overdue run covers the owner who let it
 *   slide past.
 * - **Distance never counted.** A 5,000 mi oil change on an 18,000 mi/year car
 *   comes due in about three months, not six, and a distance-only interval
 *   never notified at all. The distance due point is now turned into a date at
 *   the owner's stated rate, and the earlier of the two wins.
 *
 * Same-day reminders for one car share a banner: the catch-up screen files
 * every answer on the same day, so oil change and tire rotation (both six
 * months) used to arrive as two alerts in the same minute.
 *
 * At most about one service banner a month per car in steady state, plus the
 * monthly check-in — in keeping with "never nags daily".
 */

/** How far ahead of the due date the heads-up comes. */
export const LEAD_DAYS = 7;
/** Overdue reminders after the due date, a month apart, before the app goes
 *  quiet and leaves it to the garage screen. */
export const OVERDUE_REPEATS = 3;
export const OVERDUE_STEP_DAYS = 30;
/** A reminder about something just filed waits at least this long: a buyer who
 *  answers the catch-up at 8:55 should not be told about it at 9:00. */
export const SETTLE_HOURS = 12;

export type ServiceDue = {
  vehicleId: string;
  vehicleName: string;
  serviceType: string;
  /** The month-interval due date, if the interval has months. */
  dueAt?: string;
  /** The distance due point, if the interval has a distance and the last
   *  record an odometer. */
  dueOdometer?: number;
  lastPerformedAt: string;
  /** When the last record was written, which for a back-dated catch-up answer
   *  is long after `lastPerformedAt`. */
  filedAt: string;
};

export type Odometer = {
  /** The latest reading, and when it was taken. */
  reading: number;
  readAt: string;
  /** Distance per year at the owner's stated rate, in the reading's unit. */
  perYear: number;
};

/**
 * The date a service falls due: the month date or the distance date at the
 * stated rate, whichever comes first. Undefined when neither can be had.
 */
export function effectiveDueAt(s: ServiceDue, odometer?: Odometer): string | undefined {
  const dates: number[] = [];
  if (s.dueAt) dates.push(new Date(s.dueAt).getTime());
  if (s.dueOdometer !== undefined && odometer && odometer.perYear > 0) {
    const days = ((s.dueOdometer - odometer.reading) / odometer.perYear) * 365;
    dates.push(atHour(new Date(new Date(odometer.readAt).getTime() + days * DAY_MS)).getTime());
  }
  const valid = dates.filter((d) => !Number.isNaN(d));
  return valid.length ? new Date(Math.min(...valid)).toISOString() : undefined;
}

export type ServiceAlert = {
  vehicleId: string;
  vehicleName: string;
  serviceType: string;
  kind: "soon" | "overdue";
  /** When it fires. */
  at: string;
  /** When the service falls due. */
  dueAt: string;
  lastPerformedAt: string;
};

/**
 * Every future reminder for one service: the week-ahead heads-up while the
 * due date is ahead, then up to three overdue reminders a month apart.
 *
 * Counted from the due date, or from the filing when the record was filed
 * after it (a back-dated answer): that reminder is the first the owner hears
 * of it, so it comes the next morning, not a month on.
 */
export function serviceAlerts(s: ServiceDue, now: number, odometer?: Odometer): ServiceAlert[] {
  const due = effectiveDueAt(s, odometer);
  if (!due) return [];
  const dueAt = new Date(due).getTime();
  const settled = nextHourAfter(new Date(s.filedAt).getTime() + SETTLE_HOURS * HOUR_MS);
  const base = { vehicleId: s.vehicleId, vehicleName: s.vehicleName, serviceType: s.serviceType, dueAt: due, lastPerformedAt: s.lastPerformedAt };
  const out: ServiceAlert[] = [];

  if (settled < dueAt) {
    // Ahead of the due date at filing: one heads-up, a week before, or as
    // soon as it settles if the week had already begun.
    const soon = Math.max(atHour(new Date(dueAt - LEAD_DAYS * DAY_MS)).getTime(), settled);
    if (soon < dueAt) out.push({ ...base, kind: "soon", at: new Date(soon).toISOString() });
    for (let k = 1; k <= OVERDUE_REPEATS; k++) {
      out.push({ ...base, kind: "overdue", at: atHour(new Date(dueAt + k * OVERDUE_STEP_DAYS * DAY_MS)).toISOString() });
    }
  } else {
    for (let k = 0; k < OVERDUE_REPEATS; k++) {
      out.push({ ...base, kind: "overdue", at: atHour(new Date(settled + k * OVERDUE_STEP_DAYS * DAY_MS)).toISOString() });
    }
  }
  return out.filter((a) => new Date(a.at).getTime() > now);
}

export type AlertGroup = {
  vehicleId: string;
  vehicleName: string;
  kind: "soon" | "overdue";
  at: string;
  alerts: ServiceAlert[];
};

/**
 * One banner per car, kind and local day, soonest first. A group of one is an
 * ordinary single-service reminder.
 */
export function groupAlerts(alerts: ServiceAlert[]): AlertGroup[] {
  const groups = new Map<string, AlertGroup>();
  for (const a of alerts) {
    const d = new Date(a.at);
    const key = `${a.vehicleId}|${a.kind}|${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
    const group = groups.get(key);
    if (group) {
      group.alerts.push(a);
      if (a.at < group.at) group.at = a.at;
    } else {
      groups.set(key, { vehicleId: a.vehicleId, vehicleName: a.vehicleName, kind: a.kind, at: a.at, alerts: [a] });
    }
  }
  return [...groups.values()].sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime());
}

/** That day at the due hour, local. */
function atHour(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate(), DUE_HOUR, 0, 0, 0);
}

/** The first due hour at or after `t`. */
function nextHourAfter(t: number): number {
  const today = atHour(new Date(t)).getTime();
  return today >= t ? today : atHour(new Date(t + DAY_MS)).getTime();
}
