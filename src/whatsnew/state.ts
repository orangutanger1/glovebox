export const WHATS_NEW_SEEN_KEY = "whats_new_seen";

/**
 * A major release: one "What's new" screen, then the rate screen.
 *
 * One per version that brings something a user would notice (a new feature, or
 * a couple of smaller ones together). From 1.3.2 the id is the app version
 * (`1.3.2`); the first release predates that and is keyed by month (`2026.11`).
 * An OTA that adds features between native versions appends its own entry
 * (`1.3.2.1`, …). A version with only fixes goes in `NO_RELEASE` instead, and
 * `tests/whatsnew-state.test.ts` fails until app.json's version is in one or
 * the other.
 *
 * `since` is when the newest feature in it reached users. An install whose
 * first car is newer than that already has everything on the list, and
 * telling it what is "new" would be telling it what the app is. A fresh
 * install is never shown the release it was installed under, so no flag at
 * the end of onboarding is needed.
 */
export type Release = {
  id: string;
  since: string;
  /** Catalog keys under `whatsnew.<item>.title` / `.body`, in order. */
  items: readonly string[];
  /** Only for installs on this look; the other look never sees it. Unset is
   *  everyone. (A Mascot install that later switches to Classic does.) */
  look?: "classic" | "redesign";
};

/** Newest last. Only the newest is ever shown. */
export const RELEASES: readonly Release[] = [
  {
    id: "2026.11",
    // OTA 01a174e3: reminders a week ahead, and overdue reminders.
    since: "2026-10-25T00:00:00.000Z",
    items: ["reminders", "cards", "widget"],
  },
  {
    id: "1.3.2",
    // 1.3.2 on the App Store (phased release from 2026-11-23).
    since: "2026-11-23T00:00:00.000Z",
    items: ["warnings", "warningsTodo"],
  },
  {
    id: "1.3.2.1",
    // OTA: Classic gets Mascot's features (Next up, Today and Upcoming across
    // cars, the To-do / Care plan / History split). Mascot had them already.
    since: "2026-11-26T00:00:00.000Z",
    items: ["classicToday", "classicPlan"],
    look: "classic",
  },
];

/** Versions shipped with fixes only: nothing to announce. */
export const NO_RELEASE: readonly string[] = [
  "1.3.3", // size trim: warning-light test photos and the onnxruntime fallback out of the app
];

/** Most items one screen shows when several releases were missed. */
const MAX_ITEMS = 5;

/**
 * The release this launch should show, or null.
 *
 * `installedAt` is the install's first car. Null means there is none, which is
 * an install that never got past the vehicle step: nothing to tell it about.
 */
/** The newest release this look is shown: one meant for the other look is
 *  skipped, so it never hides an older release that is everyone's. */
export function latestFor(releases: readonly Release[], look?: "classic" | "redesign"): Release | null {
  for (let i = releases.length - 1; i >= 0; i--) {
    const r = releases[i];
    if (!r.look || !look || r.look === look) return r;
  }
  return null;
}

/** The update log in Settings: every release this look is shown, newest
 *  first. */
export function historyFor(releases: readonly Release[], look?: "classic" | "redesign"): Release[] {
  return releases.filter((r) => !r.look || !look || r.look === look).reverse();
}

export function dueRelease(input: {
  releases: readonly Release[];
  seen: string | null;
  installedAt: string | null;
  look?: "classic" | "redesign";
}): Release | null {
  const latest = latestFor(input.releases, input.look);
  if (!latest || input.seen === latest.id || !input.installedAt) return null;
  const installed = new Date(input.installedAt).getTime();
  if (!Number.isFinite(installed)) return null;
  return installed < new Date(latest.since).getTime() ? latest : null;
}

/**
 * What the launch screen lists: every release this install has not seen and
 * was installed before, newest first, so someone who skipped an update hears
 * about both. Capped at `MAX_ITEMS`; the newest release's items always come
 * first.
 */
export function unseenItems(input: {
  releases: readonly Release[];
  seen: string | null;
  installedAt: string | null;
  look?: "classic" | "redesign";
}): string[] {
  if (!input.installedAt) return [];
  const installed = new Date(input.installedAt).getTime();
  if (!Number.isFinite(installed)) return [];
  const seenAt = input.releases.findIndex((r) => r.id === input.seen);
  const items: string[] = [];
  for (let i = input.releases.length - 1; i > seenAt; i--) {
    const r = input.releases[i];
    if (installed >= new Date(r.since).getTime()) break;
    if (r.look && input.look && r.look !== input.look) continue;
    for (const item of r.items) if (!items.includes(item)) items.push(item);
  }
  return items.slice(0, MAX_ITEMS);
}
