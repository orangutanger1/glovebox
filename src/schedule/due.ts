import type { DistanceUnit } from "../units";
import { dueStatus, isTracked, nextDue, type Interval } from "./index";

type DueRecord = { service_type: string; performed_at: string; odometer?: number };

export type DueState<R extends Pick<DueRecord, "performed_at" | "odometer"> = Pick<DueRecord, "performed_at" | "odometer">> = {
  type: string;
  status: "due" | "soon" | "ok";
  dueAt?: string;
  dueOdometer?: number;
  /** How far the reading is past `dueOdometer`. Absent when there is no distance
   *  figure, no reading, or the reading has not reached it yet. */
  overBy?: number;
  /** The record the state was computed from: the latest of its type. */
  last: R;
};

/**
 * Latest record per type → nextDue → dueStatus, once.
 *
 * The garage card, the vehicle screen, the reminder collector and the
 * onboarding plan each carried their own copy of this loop, and the copies
 * drifted. When b50b2f6 shipped "Other" with no interval, the garage card
 * learned to skip an empty interval, the plan already skipped "Other" by name,
 * and the vehicle screen and the collector only skipped it by accident — an
 * empty interval yields no due figure, which reads as "ok". The next rule of
 * that shape would have had four places to land and three to miss.
 *
 * Pure over its inputs so the rule can be asserted in Node with no DB: the
 * caller reads the records, the intervals in force and the odometer, and this
 * decides what each service's state is.
 *
 * A type with no interval, or an interval with neither a month nor a distance
 * figure, produces no state at all. The app has no opinion about it: it is not
 * "on schedule", it must not take the headline from a service that has one,
 * and it must never be listed as due.
 *
 * Output order is the order the types were first seen in `records`, which for
 * `listRecords` is most-recent-first. Callers that need another order sort.
 */
export function dueStates<R extends DueRecord>(input: {
  records: R[];
  intervals: Record<string, Interval>;
  odometer?: number;
  unit: DistanceUnit;
  now: string;
}): DueState<R>[] {
  return dueDates(input.records, input.intervals).map((due) => {
    const status = dueStatus({ ...due, now: input.now, odometer: input.odometer, unit: input.unit });
    const overBy =
      due.dueOdometer !== undefined && input.odometer !== undefined && input.odometer > due.dueOdometer
        ? input.odometer - due.dueOdometer
        : undefined;
    return { type: due.type, status, dueAt: due.dueAt, dueOdometer: due.dueOdometer, overBy, last: due.last };
  });
}

export type DueDate<R> = { type: string; dueAt?: string; dueOdometer?: number; last: R };

/** The due points alone, before any reading or clock decides a status — what
 *  the reminder collector needs. Same filtering and order as `dueStates`. */
export function dueDates<R extends DueRecord>(
  records: R[],
  intervals: Record<string, Interval>,
): DueDate<R>[] {
  const latest = new Map<string, R>();
  for (const r of records) {
    const seen = latest.get(r.service_type);
    if (!seen || isLater(r, seen)) latest.set(r.service_type, r);
  }

  const out: DueDate<R>[] = [];
  for (const [type, last] of latest) {
    const interval = intervals[type];
    if (!isTracked(interval)) continue;
    const due = nextDue({ lastPerformedAt: last.performed_at, lastOdometer: last.odometer, interval });
    out.push({ type, dueAt: due.dueAt, dueOdometer: due.dueOdometer, last });
  }
  return out;
}

/**
 * Whether `a` is a later service than `b`. A later day wins; on the same day
 * the higher odometer does.
 *
 * Every record on a day is stored at noon local, so two on one day tie on
 * `performed_at` and insertion order used to decide. An old 90,000 mi entry
 * logged after the real 95,454 one on the same date became "the last oil
 * change", and the car read 454 mi over straight after being serviced.
 */
function isLater(a: DueRecord, b: DueRecord): boolean {
  const da = localDay(a.performed_at);
  const db = localDay(b.performed_at);
  if (da !== db) return da > db;
  return (a.odometer ?? -Infinity) > (b.odometer ?? -Infinity);
}

function localDay(iso: string): number {
  const d = new Date(iso);
  return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate();
}
