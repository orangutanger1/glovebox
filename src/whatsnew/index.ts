import { getState, setState } from "../db/state";
import { firstVehicleCreatedAt } from "../db/vehicles";
import { isRedesign } from "../design/theme";
import { dueRelease, historyFor, latestFor, RELEASES, unseenItems, WHATS_NEW_SEEN_KEY, type Release } from "./state";

/** The release to show on this launch, or null. Reads the database. */
export function getDueRelease(): Release | null {
  return dueRelease({
    releases: RELEASES,
    seen: getState(WHATS_NEW_SEEN_KEY),
    installedAt: firstVehicleCreatedAt(),
    look: isRedesign() ? "redesign" : "classic",
  });
}

/** The items the launch screen lists. Read before the release is marked seen. */
export function getUnseenItems(): string[] {
  return unseenItems({
    releases: RELEASES,
    seen: getState(WHATS_NEW_SEEN_KEY),
    installedAt: firstVehicleCreatedAt(),
    look: isRedesign() ? "redesign" : "classic",
  });
}

/** The newest release, for the Settings row. Null only if there are none. */
export function latestRelease(): Release | null {
  return latestFor(RELEASES, isRedesign() ? "redesign" : "classic");
}

/** Every release this look is shown, newest first, for the Settings log. */
export function releaseHistory(): Release[] {
  return historyFor(RELEASES, isRedesign() ? "redesign" : "classic");
}

export function getRelease(id: string | undefined): Release | null {
  return RELEASES.find((r) => r.id === id) ?? null;
}

/** Stamped on arrival, like the win-back: a force-quit has still seen it. */
export function markReleaseSeen(id: string): void {
  setState(WHATS_NEW_SEEN_KEY, id);
}
