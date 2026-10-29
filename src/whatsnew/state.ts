export const WHATS_NEW_SEEN_KEY = "whats_new_seen";
/** When the rate screen's Rate button was last tapped. */
export const RATE_SCREEN_RATED_KEY = "rate_screen_rated_at";

/**
 * A major release: one "What's new" screen, then the rate screen.
 *
 * Not every update earns one. A release is a few times a year, when something
 * big ships, and the id is bumped by hand (`2026.11`, the month it went out).
 * OTA updates can carry one, so it is keyed here and not on the native version.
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
};

/** Newest last. Only the newest is ever shown. */
export const RELEASES: readonly Release[] = [
  {
    id: "2026.11",
    // OTA 01a174e3: reminders a week ahead, and overdue reminders.
    since: "2026-10-25T00:00:00.000Z",
    items: ["reminders", "cards", "widget"],
  },
];

/**
 * After someone taps Rate, the screen stays away for a year. We cannot know
 * whether they rated, only that they chose to, and asking someone who just did
 * is the one thing that turns a 5-star reader into a 1-star one.
 */
export const RATE_COOLDOWN_DAYS = 365;

/** Below this, a rating count is not proof of anything, and showing "16
 *  ratings" argues the other way. */
export const PROOF_MIN_RATINGS = 50;

const DAY_MS = 24 * 60 * 60 * 1000;

/**
 * The release this launch should show, or null.
 *
 * `installedAt` is the install's first car. Null means there is none, which is
 * an install that never got past the vehicle step: nothing to tell it about.
 */
export function dueRelease(input: {
  releases: readonly Release[];
  seen: string | null;
  installedAt: string | null;
}): Release | null {
  const latest = input.releases[input.releases.length - 1];
  if (!latest || input.seen === latest.id || !input.installedAt) return null;
  const installed = new Date(input.installedAt).getTime();
  if (!Number.isFinite(installed)) return null;
  return installed < new Date(latest.since).getTime() ? latest : null;
}

/** Whether the rate screen follows "What's new". */
export function shouldShowRateScreen(input: { ratedAt: string | null; now: Date }): boolean {
  if (!input.ratedAt) return true;
  const since = input.now.getTime() - new Date(input.ratedAt).getTime();
  // An unreadable stamp is no tap. A stamp in the future (a clock moved back)
  // gives a negative gap and stays in the cooldown.
  if (!Number.isFinite(since)) return true;
  return since >= RATE_COOLDOWN_DAYS * DAY_MS;
}

export function showsProof(rating: { average: number; count: number } | null): boolean {
  return rating !== null && rating.count >= PROOF_MIN_RATINGS && rating.average > 0;
}
