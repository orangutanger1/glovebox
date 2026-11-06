export const REVIEW_LAST_ASKED_KEY = "review_last_asked_at";
export const REVIEW_ASK_COUNT_KEY = "review_ask_count";
/** Set once the subscriber's first-record ask has been spent. The key keeps
 *  its old name so installs that spent it under the tap rule stay spent. */
export const REVIEW_FIRST_ACTION_KEY = "review_first_action_asked";
/** Set once the end-of-onboarding ask has been spent. */
export const REVIEW_ONBOARDING_KEY = "review_onboarding_asked";

/** A row of `review_events`. Only "purchase" is written now; installs may
 *  still hold older kinds ("log_service", "export"), which count for nothing. */
export type ReviewEvent = { kind: string; at: string };

/**
 * iOS shows the system prompt at most three times per app per 365 days and
 * silently ignores the rest. Asking a fourth time cannot produce a prompt, so
 * we stop counting on it.
 */
export const MAX_ASKS = 3;

/** The window iOS counts those asks over. The count is per year, not per
 *  install: a user asked three times in their first month was never asked
 *  again, for as long as they kept the app. */
export const ASK_WINDOW_DAYS = 365;

const DAY_MS = 24 * 60 * 60 * 1000;

/**
 * How many of the year's asks are spent. One timestamp rather than three: the
 * count resets once the *last* ask is a year old, which is a little stricter
 * than Apple's rolling window and never looser than it.
 */
export function spentAsks(
  state: { lastAskedAt: string | null; askCount: number },
  now: Date
): number {
  if (!state.lastAskedAt) return 0;
  const since = now.getTime() - new Date(state.lastAskedAt).getTime();
  if (Number.isFinite(since) && since >= ASK_WINDOW_DAYS * DAY_MS) return 0;
  return state.askCount;
}

/**
 * The yearly budget. Every ask shares it: iOS spends the same three prompts a
 * year on any of them. There is no cooldown between asks — each trigger fires
 * at most once per install (the rate screen once per release), so the budget
 * is what keeps them from piling up.
 *
 * The launch ask (3rd, 5th, 10th open) and the happiness score were removed on
 * 2026-10-29: asks timed by a counter interrupt someone mid-task, and they
 * spent the budget the rate screen after "What's new" needs.
 */
export function canAsk(
  state: { lastAskedAt: string | null; askCount: number },
  now: Date
): boolean {
  return spentAsks(state, now) < MAX_ASKS;
}

/**
 * Near the end of onboarding, once. The user has answered the quiz and seen
 * the schedule built for their own car, which is the use Guideline 5.6.3
 * asks for; the very start of onboarding is not.
 */
export function shouldRequestOnboardingReview(
  state: { lastAskedAt: string | null; askCount: number; asked: boolean },
  now: Date
): boolean {
  return !state.asked && canAsk(state, now);
}

/**
 * A subscriber's first saved record (it was their first tap on the car until
 * 2026-09-24 — seconds after paying).
 *
 * A user who has just paid and is now reaching for the thing they paid for is
 * at the high point of the whole flow. So this asks once, at that moment, and
 * never again: `asked` is the install's record that the
 * moment was spent, whether or not iOS drew anything.
 *
 * Still gated on a purchase event. A subscriber has meaningfully used the
 * app in the sense Guideline 5.6.3 cares about: they read eleven screens
 * about their own car and paid for the schedule it built. An unpaid install's
 * first tap has done neither.
 */
export function shouldRequestFirstActionReview(
  state: { events: ReviewEvent[]; lastAskedAt: string | null; askCount: number; asked: boolean },
  now: Date
): boolean {
  if (state.asked) return false;
  if (!state.events.some((e) => e.kind === "purchase")) return false;
  return canAsk(state, now);
}
