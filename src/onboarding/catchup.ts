import type { Plan } from "./plan";
import type { WhenAnswer } from "./when";

/**
 * The questions the post-purchase catch-up asks: when each service with
 * nothing on file was last done.
 *
 * Onboarding asks about one service. Every other service in the plan is then
 * "No record", which the plan treats as due now — so the schedule a subscriber
 * has just paid for opens with most of its rows reading overdue, and not one
 * of them is a date. Asking a handful more, right after the receipt, turns
 * those rows into real due dates in one screen.
 *
 * The common services first, and no more than four: past that it is a form.
 */
export const CATCHUP_ORDER = [
  "Oil Change",
  "Tire Rotation",
  "Brake Inspection",
  "Air Filter",
  "Inspection",
] as const;

export const CATCHUP_LIMIT = 4;

/** The answers offered, from the table in `./when`. */
export const CATCHUP_WHEN = [
  "Last month",
  "3 months ago",
  "6 months ago",
  "Over a year ago",
  "Not sure",
] as const satisfies readonly WhenAnswer[];
export type CatchupWhen = (typeof CATCHUP_WHEN)[number];

/** The services to ask about, in asking order: tracked here, and unlogged. */
export function catchupServices(plan: Plan): string[] {
  const unlogged = new Set(plan.items.filter((i) => !i.logged).map((i) => i.type));
  return CATCHUP_ORDER.filter((type) => unlogged.has(type)).slice(0, CATCHUP_LIMIT);
}
