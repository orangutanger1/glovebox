import { cachedSetting } from "../db/setting";
import { convertStoredDistances } from "../db/readings";
import { deviceRegion } from "../i18n/device";
import { notifyLocaleChanged } from "../i18n/epoch";
import { defaultUnitFor, type DistanceUnit } from "./regions";

export { defaultUnitFor, type DistanceUnit } from "./regions";

/** Exact, by definition: 1 international mile is 1.609344 km. */
export const KM_PER_MILE = 1.609344;

/**
 * The unit every distance in the app is stored and shown in.
 *
 * App-wide rather than per vehicle on purpose: `service_intervals` is keyed by
 * service type alone, so "oil change every 10,000" has exactly one meaning
 * across the garage and there is no honest way to give two cars different ones.
 *
 * The row is written once, at boot, by `initDistanceUnit`: the first launch
 * that finds it missing stores the phone's regional default, and every launch
 * after reads what is stored, so a user who changed it keeps their choice.
 *
 * A missing row *between* those two moments reads as `mi`, not as the region.
 * That case is the fatal-database path and the tests, where nothing has been
 * written, and the pre-setting install: this setting shipped on 2026-08-05,
 * one day after the first store build, so the readings such an install holds
 * were collected as miles and must not be relabelled on the way past.
 */
const setting = cachedSetting<DistanceUnit>("distance_unit", (stored) =>
  stored === "km" ? "km" : "mi"
);

export function getDistanceUnit(): DistanceUnit {
  return setting.get();
}

export function setDistanceUnit(unit: DistanceUnit): void {
  setting.set(unit);
}

/** First launch picks a unit from the phone's region; every launch after that
 *  reads what is already stored, so a user who changed it keeps their choice. */
export function initDistanceUnit(): DistanceUnit {
  if (!setting.stored()) setDistanceUnit(defaultUnitFor(deviceRegion()));
  return getDistanceUnit();
}

export function convertDistance(value: number, from: DistanceUnit, to: DistanceUnit): number {
  if (from === to) return value;
  return Math.round(from === "mi" ? value * KM_PER_MILE : value / KM_PER_MILE);
}

/**
 * Switches the unit and rewrites every stored distance into it.
 *
 * Relabelling without converting is the tempting cheap version and it is a lie:
 * the 51,771 on the vehicle card would keep its digits and change its meaning,
 * and the oil change due at 56,771 would come due 5,000 kilometres after it
 * should have. So the numbers move. Odometers are whole units in both systems,
 * so each converted value is rounded once, here — an integer converted once and
 * shown forever, rather than a float re-derived at every render.
 *
 * The round trip is not exactly reversible (32,168 mi → 51,771 km → 32,168 mi
 * holds, but a value ending in an odd digit can land a unit off), which is the
 * cost of storing whole numbers and is why the settings row says out loud that
 * the readings are being converted.
 *
 * Every gauge, chip and due line on the stack was formatted in the old unit;
 * the locale signal is what remounts the tree and rebuilds them.
 */
export function changeDistanceUnit(to: DistanceUnit): void {
  const from = getDistanceUnit();
  if (from === to) return;

  convertStoredDistances(to === "km" ? KM_PER_MILE : 1 / KM_PER_MILE, () => setDistanceUnit(to));
  notifyLocaleChanged();
}
