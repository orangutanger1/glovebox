import type { DueState } from "../schedule/due";

/**
 * The car mascot's mood, from the service status it is standing in front of.
 *
 * The mascot is a status light with a face: it never says anything the
 * schedule does not. Worst state wins, so one overdue service on any car makes
 * the garage worried however many others are fine.
 *
 * - `sleepy`: nothing logged yet, so there is no schedule to be anything about.
 * - `worried`: something is overdue.
 * - `heads-up`: something falls due within the "soon" window.
 * - `happy`: everything tracked is on schedule.
 * - `celebrating`: a service was just logged. Transient, set by the screen
 *   that saw the save, never derived from the schedule.
 */
export type Mood = "happy" | "heads-up" | "worried" | "sleepy" | "celebrating";

export type Status = DueState["status"];

export function moodFor(input: { logged: number; statuses: readonly Status[] }): Mood {
  if (input.logged === 0) return "sleepy";
  if (input.statuses.includes("due")) return "worried";
  if (input.statuses.includes("soon")) return "heads-up";
  return "happy";
}
