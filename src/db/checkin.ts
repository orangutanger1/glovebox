import { getDb } from "./client";
import { getState, setState } from "./state";
import { dataChanged } from "./changes";
import { READING_TABLES } from "./readings";
import { latest } from "../checkin";
import type { Vehicle } from "./vehicles";

const key = (vehicleId: string) => `odometer_read_at:${vehicleId}`;

/** Stamped whenever the owner answers a check-in, including "no change": a
 *  car that has not moved has still been read. */
export function markOdometerRead(vehicleId: string, at: Date = new Date()): void {
  setState(key(vehicleId), at.toISOString());
  dataChanged();
}

/**
 * When the app last learned this car's reading: an answered check-in, a
 * service logged with a mileage, a fill-up, or the day the car was added.
 * Whichever is latest is what the next check-in counts a month from, so an
 * owner who logs fuel every week is never asked for a number they just gave.
 */
export function lastReadingAt(vehicle: Pick<Vehicle, "id" | "created_at">): string {
  const readings = READING_TABLES.map(
    ({ table, at }) =>
      getDb().getFirstSync<{ at: string | null }>(
        `SELECT MAX(${at}) AS at FROM ${table}
         WHERE vehicle_id = ? AND deleted_at IS NULL AND odometer IS NOT NULL`,
        [vehicle.id]
      )?.at
  );
  return (
    latest(getState(key(vehicle.id)), ...readings, vehicle.created_at) ?? vehicle.created_at
  );
}
