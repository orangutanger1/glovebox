import { useMemo } from "react";
import { t } from "../i18n";
import { vehicleSentenceName } from "../format";
import { getDistanceUnit } from "../units";
import type { Vehicle } from "../db/vehicles";
import { listRecords } from "../db/records";
import { getIntervals } from "../db/intervals";
import { getAnswers, getOnboardingVehicle } from ".";
import { buildPlan, type Plan } from "./plan";
import type { Answers } from "./state";

export type OnboardingFindings = {
  vehicle: Vehicle | null;
  /** Always a usable noun. A plain word for a car when the row is gone, so
   *  copy never reads "On your null, today." */
  vehicleName: string;
  /** The same car, named the way a sentence with "your" in front of it needs.
   *  See `vehicleSentenceName`: "Your My car" is the bug this exists for. */
  vehiclePhrase: string;
  plan: Plan;
  answers: Answers;
};

/**
 * Everything the back half of onboarding renders.
 *
 * Several screens in a row are views of the same numbers, and they have to
 * agree: one screen cannot say two services are due and the next list three.
 *
 * Every path into these screens has created a vehicle, but a resumed step is
 * persisted state and the car it names can have been deleted since. A null
 * vehicle produces an empty, honest plan rather than a crash on the screens
 * whose whole job is reassurance.
 */
export function readFindings(): OnboardingFindings {
  const vehicle = getOnboardingVehicle();
  const vehicleName = vehicle?.name ?? t("pain.vehicleFallback");
  const vehiclePhrase = vehicleSentenceName(vehicleName);
  const answers = getAnswers();
  const plan = buildPlan({
    odometer: vehicle?.odometer,
    records: vehicle ? listRecords(vehicle.id) : [],
    intervals: getIntervals(),
    answers,
    unit: getDistanceUnit(),
  });
  return { vehicle, vehicleName, vehiclePhrase, plan, answers };
}

/** Memoised per mount: the underlying rows cannot change while the flow is on
 *  screen. */
export function useOnboardingFindings(): OnboardingFindings {
  return useMemo(readFindings, []);
}
