import { getDb } from "./client";
import { row, rows } from "./row";
import { newId } from "./id";
import { dataChanged } from "./changes";
import { dueAtFor, moreUrgent, sortByUrgency, type LitColour, type Severity } from "../warnings";

export type WarningLight = {
  id: string;
  vehicle_id: string;
  symbol: string;
  severity: Severity;
  flashing?: string;
  colour?: LitColour;
  /** File name under the documents directory. */
  photo?: string;
  found_at: string;
  due_at?: string;
  remind: 0 | 1;
  resolved_at?: string;
  resolved_how?: "fixed" | "service_logged";
  created_at: string;
};

export type WarningInput = {
  symbol: string;
  severity: Severity;
  flashing?: string;
  colour?: LitColour;
  photo?: string;
  remind: boolean;
};

function openFor(vehicleId: string, symbol: string): WarningLight | null {
  return row(
    getDb().getFirstSync<WarningLight>(
      "SELECT * FROM warning_lights WHERE vehicle_id = ? AND symbol = ? AND resolved_at IS NULL ORDER BY found_at DESC LIMIT 1",
      [vehicleId, symbol],
    ),
  );
}

/** Deletes a scan photo once no open item shows it (one photo can back several lights from the same scan). */
function releasePhoto(name: string | undefined): void {
  if (!name) return;
  const used = getDb().getFirstSync<{ n: number }>(
    "SELECT COUNT(*) AS n FROM warning_lights WHERE photo = ? AND resolved_at IS NULL",
    [name],
  );
  if (used && used.n > 0) return;
  try {
    // lazily: the file system is a native module, and the data layer must load without it
    (require("../warnings/photos") as typeof import("../warnings/photos")).deleteWarningPhoto(name);
  } catch {
    // no file system here: nothing to delete
  }
}

function earlier(a: string | undefined, b: string | undefined): string | undefined {
  if (!a) return b;
  if (!b) return a;
  return a <= b ? a : b;
}

/**
 * Saves a reading. The same light on the same car while one is still open refreshes that item instead of adding a
 * second: the more urgent severity wins (with the answers that gave it), the earliest due date is kept, and a new
 * photo replaces the old one.
 */
export function recordWarning(vehicleId: string, input: WarningInput, now: Date = new Date()): WarningLight {
  const db = getDb();
  const at = now.toISOString();
  const due = dueAtFor(input.severity, now);
  const prev = openFor(vehicleId, input.symbol);
  if (prev) {
    const severity = moreUrgent(input.severity, prev.severity);
    const takeNew = severity === input.severity;
    const next: WarningLight = {
      ...prev,
      severity,
      flashing: takeNew ? input.flashing : prev.flashing,
      colour: takeNew ? input.colour : prev.colour,
      photo: input.photo ?? prev.photo,
      found_at: at,
      due_at: severity === "info" ? undefined : earlier(prev.due_at, due),
      remind: input.remind ? 1 : 0,
    };
    db.runSync(
      "UPDATE warning_lights SET severity = ?, flashing = ?, colour = ?, photo = ?, found_at = ?, due_at = ?, remind = ? WHERE id = ?",
      [next.severity, next.flashing ?? null, next.colour ?? null, next.photo ?? null, next.found_at, next.due_at ?? null, next.remind, prev.id],
    );
    if (prev.photo !== next.photo) releasePhoto(prev.photo);
    dataChanged();
    return next;
  }
  const w: WarningLight = {
    id: newId(),
    vehicle_id: vehicleId,
    symbol: input.symbol,
    severity: input.severity,
    flashing: input.flashing,
    colour: input.colour,
    photo: input.photo,
    found_at: at,
    due_at: due,
    remind: input.remind ? 1 : 0,
    created_at: at,
  };
  db.runSync(
    `INSERT INTO warning_lights (id, vehicle_id, symbol, severity, flashing, colour, photo, found_at, due_at, remind, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
    [w.id, w.vehicle_id, w.symbol, w.severity, w.flashing ?? null, w.colour ?? null, w.photo ?? null, w.found_at, w.due_at ?? null, w.remind, w.created_at],
  );
  dataChanged();
  return w;
}

/** Open items for a live car, most urgent first. */
export function openWarnings(vehicleId: string): WarningLight[] {
  const list = rows(
    getDb().getAllSync<WarningLight>(
      `SELECT w.* FROM warning_lights w JOIN vehicles v ON v.id = w.vehicle_id
       WHERE w.vehicle_id = ? AND w.resolved_at IS NULL AND v.deleted_at IS NULL
       ORDER BY w.due_at IS NULL, w.due_at ASC, w.found_at ASC`,
      [vehicleId],
    ),
  );
  return sortByUrgency(list);
}

/** Every open item that wants reminders (has a due date, remind on) on a live car, with the car's name. */
export function allOpenWarningsWithReminders(): (WarningLight & { vehicle_name: string })[] {
  return rows(
    getDb().getAllSync<WarningLight & { vehicle_name: string }>(
      `SELECT w.*, v.name AS vehicle_name FROM warning_lights w JOIN vehicles v ON v.id = w.vehicle_id
       WHERE w.resolved_at IS NULL AND v.deleted_at IS NULL AND w.remind = 1 AND w.due_at IS NOT NULL
       ORDER BY w.due_at ASC`,
      [],
    ),
  );
}

export function getWarning(id: string): WarningLight | null {
  return row(getDb().getFirstSync<WarningLight>("SELECT * FROM warning_lights WHERE id = ?", [id]));
}

export function setRemind(id: string, remind: boolean): void {
  getDb().runSync("UPDATE warning_lights SET remind = ? WHERE id = ?", [remind ? 1 : 0, id]);
  dataChanged();
}

export function resolveWarning(id: string, how: "fixed" | "service_logged", now: Date = new Date()): void {
  const photo = getWarning(id)?.photo;
  getDb().runSync("UPDATE warning_lights SET resolved_at = ?, resolved_how = ? WHERE id = ? AND resolved_at IS NULL", [
    now.toISOString(),
    how,
    id,
  ]);
  releasePhoto(photo);
  dataChanged();
}
