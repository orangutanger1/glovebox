import { getState, setState } from "../db/state";
import { firstVehicleCreatedAt } from "../db/vehicles";
import { dueRelease, RELEASES, WHATS_NEW_SEEN_KEY, type Release } from "./state";

/** The release to show on this launch, or null. Reads the database. */
export function getDueRelease(): Release | null {
  return dueRelease({
    releases: RELEASES,
    seen: getState(WHATS_NEW_SEEN_KEY),
    installedAt: firstVehicleCreatedAt(),
  });
}

export function getRelease(id: string | undefined): Release | null {
  return RELEASES.find((r) => r.id === id) ?? null;
}

/** Stamped on arrival, like the win-back: a force-quit has still seen it. */
export function markReleaseSeen(id: string): void {
  setState(WHATS_NEW_SEEN_KEY, id);
}
