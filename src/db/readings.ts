import { getDb } from "./client";
import { dataChanged } from "./changes";
import { row } from "./row";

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

type ReadingTable = (typeof READING_TABLES)[number]["table"];

/** The high-water mark: a reading attached to a row never lowers the car's,
 *  so a job or fill logged for an older date cannot walk the odometer back. */
export function raiseOdometer(vehicleId: string, odometer: number): void {
  getDb().runSync(
    `UPDATE vehicles SET odometer = ?
     WHERE id = ? AND (odometer IS NULL OR odometer < ?)`,
    [odometer, vehicleId, odometer]
  );
}

/**
 * The other half of the high-water rule: a row that raised the reading and is
 * then deleted takes the reading back down with it.
 *
 * Until this existed the mark only ever went up. A fill fat-fingered at
 * 842,100 put 842,100 on the dash, every distance-based service went "due",
 * and deleting the fill changed nothing — the only way the number came off
 * was deleting the car and its whole history with it.
 *
 * Only a delete of a row at the mark moves it: a deleted row below the
 * reading was never what the reading was based on. It lands on the highest
 * surviving reading across the services, the fills and the reading the owner
 * typed themselves (`odometer_dash`), or on "not set" when none of those
 * exist — the app no longer knows a reading, and saying so is better than
 * keeping the number the user just said was wrong.
 *
 * The typed reading is in the set because a row can *equal* the mark without
 * having raised it: the log form prefills the dash reading, so the first
 * service logged after onboarding sits exactly on it. Without the floor,
 * deleting that row took the owner's own number off the dash.
 */
function rewindOdometer(vehicleId: string, removed: number): void {
  const surviving = [
    ...READING_TABLES.map(
      ({ table }) =>
        `SELECT odometer AS o FROM ${table}
          WHERE vehicle_id = ? AND deleted_at IS NULL AND odometer IS NOT NULL`
    ),
    `SELECT odometer_dash AS o FROM vehicles
      WHERE id = ? AND odometer_dash IS NOT NULL`,
  ];
  getDb().runSync(
    `UPDATE vehicles SET odometer = (
       SELECT MAX(o) FROM (${surviving.join(" UNION ALL ")})
     )
     WHERE id = ? AND odometer IS NOT NULL AND odometer <= ?`,
    [...READING_TABLES.map(() => vehicleId), vehicleId, vehicleId, removed]
  );
}

function readingOf(table: ReadingTable, id: string): { vehicle_id: string; odometer?: number } | null {
  return row(
    getDb().getFirstSync<{ vehicle_id: string; odometer?: number }>(
      `SELECT vehicle_id, odometer FROM ${table} WHERE id = ?`,
      [id]
    )
  );
}

/** Never deletes. Sets a tombstone so the row stays recoverable and stays in
 *  the export. The vehicle's reading follows the row out if this is the row
 *  that set it — see `rewindOdometer`. */
export function softDeleteReading(table: ReadingTable, id: string): void {
  const r = readingOf(table, id);
  getDb().runSync(`UPDATE ${table} SET deleted_at = ? WHERE id = ?`, [new Date().toISOString(), id]);
  if (r?.odometer !== undefined) rewindOdometer(r.vehicle_id, r.odometer);
}

export function undoDeleteReading(table: ReadingTable, id: string): void {
  getDb().runSync(`UPDATE ${table} SET deleted_at = NULL WHERE id = ?`, [id]);
  const r = readingOf(table, id);
  if (r?.odometer !== undefined) raiseOdometer(r.vehicle_id, r.odometer);
}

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
