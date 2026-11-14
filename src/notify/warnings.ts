import type { Severity } from "../warnings/catalog";

/** At most this many of the MAX_SCHEDULED slots go to warning lights, so a red light can't crowd out the rest. */
export const MAX_WARNING_SLOTS = 8;

const HOUR = 9;

/**
 * The next `count` reminder times for an open warning light, ISO, all after `now`:
 * stop -> the morning after it was found at 09:00 local, then every 2 days; soon -> its due date at 09:00 local,
 * then weekly; info -> none. Built from local calendar days, so 09:00 stays 09:00 across a DST change.
 */
export function warningAlertTimes(w: { severity: Severity; found_at: string; due_at?: string }, now: number, count = 3): string[] {
  if (w.severity === "info") return [];
  let start: Date;
  let step: number;
  if (w.severity === "stop") {
    const f = new Date(w.found_at);
    start = new Date(f.getFullYear(), f.getMonth(), f.getDate() + 1, HOUR);
    step = 2;
  } else {
    const d = new Date(w.due_at ?? w.found_at);
    start = new Date(d.getFullYear(), d.getMonth(), d.getDate(), HOUR);
    step = 7;
  }
  const out: string[] = [];
  for (let k = 0; out.length < count && k < 1000; k++) {
    const at = new Date(start.getFullYear(), start.getMonth(), start.getDate() + k * step, HOUR);
    if (at.getTime() > now) out.push(at.toISOString());
  }
  return out;
}
