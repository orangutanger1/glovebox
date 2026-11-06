import { addRecord } from "../db/records";
import type { Vehicle } from "../db/vehicles";
import { noonDaysAgo } from "../format";
import { getDistanceUnit } from "../units";
import { distancePerYearFor, odometerDaysAgo } from "./plan";
import type { Answers } from "./state";

/**
 * "When was it last done?", as the onboarding service question and the
 * post-purchase catch-up ask it: the days back each answer files the record
 * at, and its chip copy. Approximate answers are allowed. "Not sure" files
 * nothing, which is the safe direction to be wrong in, since the app then
 * treats the service as due now.
 */
export const WHEN_ANSWERS = {
  "Just now": { daysAgo: 0, key: "onboardingB.service.ago.now" },
  "Last month": { daysAgo: 30, key: "onboardingB.service.ago.lastMonth" },
  "3 months ago": { daysAgo: 90, key: "onboardingB.service.ago.months3" },
  "6 months ago": { daysAgo: 180, key: "onboardingB.service.ago.months6" },
  "Over a year ago": { daysAgo: 400, key: "subscribed.catchup.overYear" },
  "Not sure": { daysAgo: null, key: "onboardingB.service.ago.notSure" },
} as const satisfies Record<string, { daysAgo: number | null; key: string }>;

export type WhenAnswer = keyof typeof WHEN_ANSWERS;

/**
 * Files a service `daysAgo` days back, with the odometer counted back from
 * today's reading at the rate the drive question established. Filing a
 * six-month-old oil change at today's mileage claims the car has not moved
 * since, and pushed the next mileage-due point a whole interval into the
 * future.
 */
export function fileRecordDaysAgo(
  vehicle: Vehicle,
  serviceType: string,
  daysAgo: number,
  answers: Answers
) {
  return addRecord({
    vehicle_id: vehicle.id,
    service_type: serviceType,
    performed_at: noonDaysAgo(daysAgo).toISOString(),
    odometer:
      vehicle.odometer === undefined
        ? undefined
        : odometerDaysAgo(vehicle.odometer, distancePerYearFor(answers, getDistanceUnit()), daysAgo),
  });
}
