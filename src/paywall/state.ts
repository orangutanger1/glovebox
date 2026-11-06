/**
 * The two decisions behind the wall, kept pure.
 *
 * Split from the database the same way `winback/state` is: both are read on
 * every launch and the cost of either being wrong is an existing user opening
 * the app to a paywall in front of their own service history, so both are
 * asserted in Node rather than on a device.
 */

/**
 * Whether this install was promised a free tier.
 *
 * Written exactly once, on the first launch of the build that introduced the
 * wall, and read on every launch after. It is not derived on the fly because
 * the only evidence available — "was onboarding already complete?" — stops
 * being true the moment a grandfathered user taps Replay onboarding in
 * Settings, and recomputing there would take the free app away from someone
 * for looking at the flow again.
 */
export const GRANDFATHERED_KEY = "paywall_grandfathered";

/**
 * The one-time answer, given the row that may or may not be there yet.
 *
 * `stored` is the `app_state` value: null the first time this build runs, and
 * "true"/"false" forever after. An install that had already finished
 * onboarding did so under a build that offered a free tier and let the user
 * decline both asks, so it keeps that app. A fresh install has been promised
 * nothing.
 */
export function grandfatherOnFirstRun(input: {
  stored: string | null;
  isOnboarded: boolean;
}): boolean {
  if (input.stored !== null) return input.stored === "true";
  return input.isOnboarded;
}

export type LockInput = {
  /** `null` when the store could not answer. */
  isPro: boolean | null;
  grandfathered: boolean;
};

/**
 * Whether a finished install's launch is closed to this user.
 *
 * Only a store that said "not Pro" locks. An unknown entitlement read as
 * "not Pro" would put the wall in front of a paying subscriber who launched
 * with no signal, which looks like the subscription has lapsed.
 */
export function isLocked(input: LockInput): boolean {
  return !input.grandfathered && input.isPro === false;
}
