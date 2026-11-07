import { softDeleteRecord } from "../db/records";
import { createVehicle, updateVehicleIdentity, type Vehicle } from "../db/vehicles";
import {
  getAnswers,
  getOnboardingServiceRecordId,
  getOnboardingVehicle,
  setAnswers,
  setOnboardingServiceRecordId,
  setOnboardingVehicleId,
} from ".";
import { WHEN_ANSWERS, fileRecordDaysAgo } from "./when";
import type { ServiceTypeAnswer, ServiceWhenAnswer } from "./state";

/**
 * What the vehicle question writes on Continue.
 *
 * Stepping back to that screen and forward again must correct the car, not
 * add a second one to the garage, but only the car this run of onboarding
 * created. Reaching for the first vehicle in the garage instead is how
 * "Replay onboarding" came to rename a car the user had owned for a year.
 *
 * `adopt` is for a replay that this run does not own a car for. The settings
 * screen promises that one adds a vehicle, and for a subscriber it does. The
 * one exception is the grandfathered free garage, which holds a single car:
 * writing a new row here was the way around the gate on the garage's own Add
 * button, so that user re-describes the car they have — the one the form was
 * prefilled from, so nothing they leave alone changes.
 */
export function answerVehicle(
  identity: Parameters<typeof createVehicle>[0],
  adopt: Vehicle | null
): void {
  const existing = getOnboardingVehicle();
  if (existing) {
    updateVehicleIdentity(existing.id, identity);
  } else if (adopt) {
    updateVehicleIdentity(adopt.id, identity);
    setOnboardingVehicleId(adopt.id);
  } else {
    setOnboardingVehicleId(createVehicle(identity).id);
  }
}

/** "Something else" is a chip, not a service. It lands in the same catch-all
 *  bucket the log form uses, and the plan leaves that bucket out of the list. */
export function recordType(answer: ServiceTypeAnswer): string {
  return answer === "Something else" ? "Other" : answer;
}

/**
 * What the service question writes on Continue.
 *
 * Stepping back into that screen and answering again must correct the record
 * rather than stack a second one, whatever type it carried, so the row this
 * run wrote last time is cleared — and only that row. It used to clear every
 * record of the chosen type on the car, which on a replay over a car with a
 * year of oil changes deleted the lot. Clearing runs even for "Not sure",
 * which writes nothing, or a user who downgraded their answer kept a date they
 * had just taken back.
 */
export function answerService(type: ServiceTypeAnswer, when: ServiceWhenAnswer): void {
  const daysAgo = WHEN_ANSWERS[when].daysAgo;
  const vehicle = getOnboardingVehicle();

  if (vehicle) {
    const written = getOnboardingServiceRecordId();
    if (written) softDeleteRecord(written);
    setOnboardingServiceRecordId(null);

    if (daysAgo !== null) {
      setOnboardingServiceRecordId(
        fileRecordDaysAgo(vehicle, recordType(type), daysAgo, getAnswers()).id
      );
    }
  }

  setAnswers({ service: type, serviceWhen: when });
}
