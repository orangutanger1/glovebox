import { getDb } from "../db/client";
import { getState, setState } from "../db/state";
import {
  dueRelease,
  shouldShowRateScreen,
  RELEASES,
  RATE_SCREEN_RATED_KEY,
  WHATS_NEW_SEEN_KEY,
  type Release,
} from "./state";

/** When this install made its first car, deleted cars included. */
function installedAt(): string | null {
  const row = getDb().getFirstSync<{ at: string | null }>(
    "SELECT MIN(created_at) AS at FROM vehicles"
  );
  return row?.at ?? null;
}

/** The release to show on this launch, or null. Reads the database. */
export function getDueRelease(): Release | null {
  return dueRelease({
    releases: RELEASES,
    seen: getState(WHATS_NEW_SEEN_KEY),
    installedAt: installedAt(),
  });
}

export function getRelease(id: string | undefined): Release | null {
  return RELEASES.find((r) => r.id === id) ?? null;
}

/** Stamped on arrival, like the win-back: a force-quit has still seen it. */
export function markReleaseSeen(id: string): void {
  setState(WHATS_NEW_SEEN_KEY, id);
}

export function rateScreenDue(now: Date = new Date()): boolean {
  return shouldShowRateScreen({ ratedAt: getState(RATE_SCREEN_RATED_KEY), now });
}

export function markRateTapped(now: Date = new Date()): void {
  setState(RATE_SCREEN_RATED_KEY, now.toISOString());
}
