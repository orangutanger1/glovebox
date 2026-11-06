import { getDb } from "./client";
import { dataChanged } from "./changes";

/**
 * Every table whose rows carry an odometer reading, with the column that dates
 * the reading. A new one has to be listed here or the unit switch leaves it in
 * the old unit, a delete rewinds past it, and the check-in asks for a number
 * it was just given.
 */
export const READING_TABLES = [
  { table: "service_records", at: "performed_at" },
  { table: "fuel_entries", at: "filled_at" },
] as const;

/** Every stored distance: the readings, the vehicle's own two, and the
 *  interval figures. */
const DISTANCE_COLUMNS: readonly (readonly [table: string, column: string])[] = [
  ["vehicles", "odometer"],
  ["vehicles", "odometer_dash"],
  ...READING_TABLES.map((r) => [r.table, "odometer"] as const),
  ["service_intervals", "distance"],
];

/**
 * Multiplies every stored distance by `factor`, rounded to whole units, in one
 * transaction with `commit`: a garage half in miles and half in kilometres is
 * not a state any screen can render honestly.
 */
export function convertStoredDistances(factor: number, commit: () => void): void {
  const db = getDb();
  db.withTransactionSync(() => {
    for (const [table, column] of DISTANCE_COLUMNS) {
      db.runSync(
        `UPDATE ${table} SET ${column} = CAST(ROUND(${column} * ?) AS INTEGER) WHERE ${column} IS NOT NULL`,
        [factor]
      );
    }
    commit();
  });
  dataChanged();
}
