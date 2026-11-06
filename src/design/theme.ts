import { getVariant } from "../experiments";

/**
 * Whether this install sees the redesign (arm A of `app_design`).
 *
 * Read at render time, never at module scope: the arm is written in the root
 * layout's boot effect, after the first modules — and the first frame — have
 * already been evaluated. A style map built at import would freeze every fresh
 * install into the classic look.
 *
 * Cached once assigned, because the row is written once and never changes,
 * and buttons render often enough that a SQLite read per render adds up. No
 * assignment is not cached: it is "not assigned yet" on the very first frame
 * of a fresh install, and "classic" for everyone else.
 */
let cached: boolean | undefined;

/**
 * Test builds only: the `redesign-check` EAS profile pins an arm so a phone that
 * already has the app — and so has no `app_design` row and would stay classic —
 * can look at arm A. Inlined at bundle time; unset for every store build.
 */
const PINNED = process.env.EXPO_PUBLIC_APP_DESIGN;

export function isRedesign(): boolean {
  if (PINNED === "redesign" || PINNED === "classic") return PINNED === "redesign";
  if (cached !== undefined) return cached;
  const arm = getVariant("app_design");
  if (arm === null) return false;
  cached = arm === "redesign";
  return cached;
}

/** Test seam: forget the cached arm so a test can switch it. */
export function resetDesignCache(): void {
  cached = undefined;
}
