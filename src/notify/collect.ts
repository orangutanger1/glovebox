import { getVehicle, listVehicles, type Vehicle } from "../db/vehicles";
import { allOpenWarningsWithReminders } from "../db/warnings";
import { MAX_WARNING_SLOTS, warningAlertTimes } from "./warnings";
import type { Severity } from "../warnings/catalog";
import { listRecords } from "../db/records";
import { getIntervals } from "../db/intervals";
import { dueDates } from "../schedule/due";
import type { Interval } from "../schedule";
import { selectReminders, type Reminder } from "./select";
import { lastReadingAt } from "../db/checkin";
import { datedDocuments } from "../db/documents";
import { MAX_CHECKINS, nextCheckinAt } from "../checkin";
import { expiryAlerts, type DocumentKind } from "../documents";
import { getDistanceUnit } from "../units";
import { getAnswers } from "../onboarding";
import { distancePerYearFor } from "../onboarding/plan";
import {
  effectiveDueAt,
  serviceAlerts,
  type Odometer,
  type ServiceAlert,
  type ServiceDue,
} from "./plan";

/**
 * What the app would schedule right now, read from the records.
 *
 * Split out of `../notify` for the same reason `./select` was: that module
 * calls `setNotificationHandler` at import time, so anything that only wants
 * to *know* the next reminder — the onboarding preview, a test — had to drag
 * expo-notifications in behind it.
 */

/**
 * Due dates, not the schedule: month intervals only, so a distance-only
 * service has none here though `collectServiceAlerts` may still fire for it.
 * The onboarding preview and the garage card show these, and the
 * `app_design` test is reading both screens, so they stay as they are.
 *
 * Across every vehicle, or across one, which is what the onboarding preview
 * needs: a replay runs in a garage that already holds other cars.
 */
function allDueDates(vehicleId?: string): Reminder[] {
  const intervals = getIntervals();
  const out: Reminder[] = [];
  for (const vehicle of listVehicles()) {
    if (vehicleId && vehicle.id !== vehicleId) continue;
    for (const s of dueDates(listRecords(vehicle.id), intervals)) {
      if (!s.dueAt) continue;
      out.push({
        vehicleId: vehicle.id,
        vehicleName: vehicle.name,
        serviceType: s.type,
        dueAt: s.dueAt,
        lastPerformedAt: s.last.performed_at,
      });
    }
  }
  return out;
}

/** The future month-interval due dates, soonest first, or an empty list. */
export function upcomingDueDates(
  vehicleId?: string,
  limit: number = 1,
  now: number = Date.now(),
): Reminder[] {
  return selectReminders(allDueDates(vehicleId), now, limit);
}

export function nextDueDate(
  vehicleId?: string,
  now: number = Date.now(),
): Reminder | undefined {
  return upcomingDueDates(vehicleId, 1, now)[0];
}

export type CheckinReminder = { vehicleId: string; vehicleName: string; at: string };

/**
 * One odometer check-in per car, soonest first, for at most `MAX_CHECKINS`
 * cars. See `../checkin` for why the date steps a month at a time.
 */
export function collectCheckins(now: number = Date.now()): CheckinReminder[] {
  return listVehicles()
    .map((v) => ({ vehicleId: v.id, vehicleName: v.name, at: nextCheckinAt(lastReadingAt(v), now) }))
    .sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime())
    .slice(0, MAX_CHECKINS);
}

export type DocumentReminder = {
  documentId: string;
  vehicleId: string;
  vehicleName: string;
  kind: DocumentKind;
  issuer?: string;
  expiresAt: string;
  daysLeft: number;
  at: string;
};

/** Every future expiry alert across the garage, soonest first. */
export function collectDocumentAlerts(now: number = Date.now()): DocumentReminder[] {
  const out: DocumentReminder[] = [];
  for (const d of datedDocuments()) {
    for (const alert of expiryAlerts(d.expires_at, now)) {
      out.push({
        documentId: d.id,
        vehicleId: d.vehicle_id,
        vehicleName: d.vehicle_name,
        kind: d.kind,
        issuer: d.issuer,
        expiresAt: d.expires_at!,
        daysLeft: alert.daysLeft,
        at: alert.at,
      });
    }
  }
  return out.sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime());
}

export type WarningAlert = {
  warningId: string;
  vehicleId: string;
  vehicleName: string;
  symbol: string;
  severity: Severity;
  at: string;
};

/** Reminders for open warning lights (remind on, live cars), soonest first, capped at MAX_WARNING_SLOTS. */
export function collectWarningAlerts(now: number = Date.now()): WarningAlert[] {
  const out: WarningAlert[] = [];
  for (const w of allOpenWarningsWithReminders()) {
    for (const at of warningAlertTimes(w, now)) {
      out.push({ warningId: w.id, vehicleId: w.vehicle_id, vehicleName: w.vehicle_name, symbol: w.symbol, severity: w.severity, at });
    }
  }
  return out.sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime()).slice(0, MAX_WARNING_SLOTS);
}

/**
 * Every future service reminder across the garage, soonest first: the
 * week-ahead heads-up, then the overdue run. See `./plan` for the rules.
 */
export function collectServiceAlerts(now: number = Date.now()): ServiceAlert[] {
  const intervals = getIntervals();
  const perYear = statedPerYear();
  const out: ServiceAlert[] = [];
  for (const vehicle of listVehicles()) {
    const odometer = odometerOf(vehicle, perYear);
    for (const due of servicesDue(vehicle, intervals)) {
      out.push(...serviceAlerts(due, now, odometer));
    }
  }
  return out.sort((a, b) => new Date(a.at).getTime() - new Date(b.at).getTime());
}

/**
 * The car's soonest due date still ahead, distance included, for the
 * check-in's "next up" line. Undefined when nothing is dated or ahead.
 */
export function nextDueFor(
  vehicleId: string,
  now: number = Date.now(),
): { serviceType: string; dueAt: string } | undefined {
  const vehicle = getVehicle(vehicleId);
  if (!vehicle) return undefined;
  const odometer = odometerOf(vehicle, statedPerYear());
  let best: { serviceType: string; dueAt: string } | undefined;
  for (const due of servicesDue(vehicle, getIntervals())) {
    const at = effectiveDueAt(due, odometer);
    if (!at || new Date(at).getTime() <= now) continue;
    if (!best || at < best.dueAt) best = { serviceType: due.serviceType, dueAt: at };
  }
  return best;
}

function servicesDue(vehicle: Vehicle, intervals: Record<string, Interval>): ServiceDue[] {
  return dueDates(listRecords(vehicle.id), intervals).map((s) => ({
    vehicleId: vehicle.id,
    vehicleName: vehicle.name,
    serviceType: s.type,
    dueAt: s.dueAt,
    dueOdometer: s.dueOdometer,
    lastPerformedAt: s.last.performed_at,
    filedAt: s.last.created_at,
  }));
}

/**
 * Distance due points become dates at the rate the owner stated in the quiz,
 * from the car's latest reading. One rate for the whole garage, because it is
 * the only one the app was ever told; a car with no reading counts by months.
 */
function statedPerYear(): number {
  return distancePerYearFor(getAnswers(), getDistanceUnit());
}

function odometerOf(vehicle: Vehicle, perYear: number): Odometer | undefined {
  if (vehicle.odometer === undefined) return undefined;
  return { reading: vehicle.odometer, readAt: lastReadingAt(vehicle), perYear };
}
