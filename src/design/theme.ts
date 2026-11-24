import { getVariant } from "../experiments";
import { deleteState, getState, setState } from "../db/state";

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
  const override = getThemeOverride();
  if (override !== null) {
    cached = override === "redesign";
    return cached;
  }
  const arm = getVariant("app_design");
  if (arm === null) return false;
  cached = arm === "redesign";
  return cached;
}

export type Theme = "classic" | "redesign";

/**
 * The look the user picked in Settings, or null when they never picked one.
 *
 * Kept apart from the `experiment.app_design` row on purpose: that row is the
 * record of the arm the install was assigned and is never rewritten (see
 * src/experiments). Analytics keeps reporting the assigned arm as
 * `exp_app_design` and adds `theme` / `theme_override`, so the read can drop
 * installs that switched.
 */
const OVERRIDE_KEY = "design.theme";

export function getThemeOverride(): Theme | null {
  let raw: string | null;
  try {
    raw = getState(OVERRIDE_KEY);
  } catch {
    return null;
  }
  return raw === "classic" || raw === "redesign" ? raw : null;
}

/** Stores the choice. The caller reloads the app: styles are read all over
 *  the tree, and a reload is the one way every screen picks the new look up. */
export function setThemeOverride(theme: Theme | null): void {
  if (theme === null) deleteState(OVERRIDE_KEY);
  else setState(OVERRIDE_KEY, theme);
  cached = undefined;
}

/** For analytics: the look on screen and whether the user chose it. */
export function themeProperties(): { theme: Theme; theme_override: boolean } {
  try {
    return { theme: isRedesign() ? "redesign" : "classic", theme_override: getThemeOverride() !== null };
  } catch {
    return { theme: "classic", theme_override: false };
  }
}

/** Test seam: forget the cached arm so a test can switch it. */
export function resetDesignCache(): void {
  cached = undefined;
}
