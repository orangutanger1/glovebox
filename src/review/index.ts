import { DAY_MS } from "../time";
import { track } from "../analytics";
import { getDb } from "../db/client";
import { getState, setState } from "../db/state";
import {
  canAsk,
  shouldRequestFirstActionReview,
  shouldRequestOnboardingReview,
  spentAsks,
  REVIEW_LAST_ASKED_KEY,
  REVIEW_ASK_COUNT_KEY,
  REVIEW_FIRST_ACTION_KEY,
  REVIEW_ONBOARDING_KEY,
  RATE_SCREEN_RATED_KEY,
  shouldShowRateScreen,
  type ReviewEvent,
} from "./state";

/**
 * How long an ask waits after it is triggered, so StoreKit presents onto a
 * screen that has settled rather than one mid-transition.
 */
const SETTLE_MS = 1200;

/**
 * Loaded on use, never at import.
 *
 * `expo-store-review` resolves its native module the moment the module is
 * evaluated, so a top-level import throws "Cannot find native module
 * 'ExpoStoreReview'" in any binary compiled before the package was added — and
 * because this module is reached from the root layout, that throw took the
 * whole app down at boot with no screen and no recoverable state. Two builds
 * share a runtime version whenever the app version does not change, so that is
 * not a hypothetical: an OTA update carrying this file lands on the previous
 * native build and bricks it.
 *
 * Deferring the require moves the failure inside `maybeRequestReview`, where it
 * is already caught, and the worst outcome becomes a rating prompt that does
 * not appear.
 */
function loadStoreReview(): typeof import("expo-store-review") {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  return require("expo-store-review");
}

/**
 * Notes a purchase or restore, which gates the first-record ask. Recorded
 * only: the ask itself waits for a later completed action, because a rating
 * prompt stacked on a purchase confirmation is two modals about money in a
 * row. Silent, because it sits on the success path of a sale.
 */
export function notePurchase(): void {
  try {
    getDb().runSync("INSERT INTO review_events (kind, at) VALUES (?, ?)", [
      "purchase",
      new Date().toISOString(),
    ]);
  } catch {
    // Not worth an error on a successful purchase.
  }
}

/**
 * Only the window that can still matter: the first-record ask wants a purchase
 * from the last month, and the rows are pruned on the same boundary to stop
 * the table growing forever.
 */
const RELEVANT_DAYS = 30;

function recentEvents(): ReviewEvent[] {
  const cutoff = new Date(Date.now() - RELEVANT_DAYS * DAY_MS).toISOString();
  getDb().runSync("DELETE FROM review_events WHERE at < ?", [cutoff]);
  return getDb().getAllSync<ReviewEvent>("SELECT kind, at FROM review_events WHERE at >= ?", [
    cutoff,
  ]);
}

/**
 * The ask after a saved service or fill-up: the subscriber's one ask on their
 * first saved record.
 *
 * The extra ask used to fire on the subscriber's first *tap* on the car
 * screen, which is seconds after the receipt. On 2026-09-24 a buyer was asked
 * for a rating 18 s after paying (and 50 s after the onboarding ask), and was
 * in Customer Center asking for a refund a minute and a half later. A saved
 * record is the first moment the app has done its job for them; a tap is only
 * the moment they went looking for it.
 *
 * Call it once the record is committed; it waits out the navigation itself.
 * Not tied to the screen: the form that saved has already popped.
 *
 * The flag is set the moment the decision is yes, before StoreKit is asked,
 * so two saves in quick succession cannot spend the moment twice. An install
 * that has not paid keeps the flag clear: the purchase may come later, and the
 * first save after it is still the first that counts.
 */
export function requestReviewAfterLog(): void {
  if (afterLogTimer) clearTimeout(afterLogTimer);
  afterLogTimer = setTimeout(() => {
    afterLogTimer = null;
    void askAfterLog();
  }, SETTLE_MS);
}

let afterLogTimer: ReturnType<typeof setTimeout> | null = null;

async function askAfterLog(): Promise<void> {
  try {
    const state = { ...readState(), asked: getState(REVIEW_FIRST_ACTION_KEY) !== null };
    const now = new Date();
    if (shouldRequestFirstActionReview(state, now)) {
      setState(REVIEW_FIRST_ACTION_KEY, now.toISOString());
      await ask(state, now, "first_log");
    }
  } catch {
    // Never the reason a save looks like it failed.
  }
}

/**
 * The end-of-onboarding ask, once per install. Called from the screen just
 * before the paywall, and returns the cancel for its delay. Flag set before
 * StoreKit is asked, as with the first-action ask.
 */
export function requestReviewInOnboarding(): () => void {
  const timer = setTimeout(() => void askInOnboarding(), SETTLE_MS);
  return () => clearTimeout(timer);
}

async function askInOnboarding(): Promise<void> {
  try {
    const state = { ...readState(), asked: getState(REVIEW_ONBOARDING_KEY) !== null };
    const now = new Date();
    if (!shouldRequestOnboardingReview(state, now)) return;
    setState(REVIEW_ONBOARDING_KEY, now.toISOString());
    await ask(state, now, "onboarding");
  } catch {
    // A rating prompt never holds up onboarding.
  }
}

function readState(): { events: ReviewEvent[]; lastAskedAt: string | null; askCount: number } {
  const askCount = Number(getState(REVIEW_ASK_COUNT_KEY) ?? "0");
  return {
    events: recentEvents(),
    lastAskedAt: getState(REVIEW_LAST_ASKED_KEY),
    askCount: Number.isFinite(askCount) ? askCount : 0,
  };
}

/** Which rule decided to ask. Sent with every `review_prompt`. ("launch",
 *  "happiness" and "rate_screen" are retired; older events still carry them.) */
type ReviewTrigger = "onboarding" | "first_log" | "whats_new";

/**
 * Spends one of the year's asks and hands the prompt to StoreKit.
 *
 * Every ask that got past its rule is reported as `review_prompt`, with what
 * became of it: `requested` reached StoreKit, `no_action` means the device
 * cannot show a prompt at all, `failed` means StoreKit threw. `requested` is
 * the most we can know — iOS never says whether it drew anything — so the
 * useful reading is prompts requested against ratings in App Store Connect,
 * by day and by trigger.
 */
async function ask(
  state: { lastAskedAt: string | null; askCount: number },
  now: Date,
  trigger: ReviewTrigger,
  extra?: Record<string, string | number>
): Promise<"requested" | "no_action"> {
  const askNumber = spentAsks(state, now) + 1;
  const report = (outcome: "requested" | "no_action" | "failed") =>
    track("review_prompt", { trigger, outcome, ask_number: askNumber, ...extra });
  try {
    const StoreReview = loadStoreReview();
    if (!(await StoreReview.hasAction())) {
      report("no_action");
      return "no_action";
    }

    setState(REVIEW_LAST_ASKED_KEY, now.toISOString());
    // Counted within the year, so a count that has aged out starts over.
    setState(REVIEW_ASK_COUNT_KEY, String(askNumber));
    await StoreReview.requestReview();
    report("requested");
    return "requested";
  } catch (error) {
    report("failed");
    throw error;
  }
}

/**
 * Apple's own "Enjoying Wrenchy?" prompt, right after "What's new" closes.
 *
 * It replaced the app's rate screen (2026-11-24, user's call): one sheet
 * instead of a screen and then a sheet. Asked after a settle, so StoreKit
 * draws over the garage rather than mid-transition, and only while the year's
 * three asks last; iOS may still draw nothing, and never says. An install that
 * tapped Rate on the old screen within the last year is left alone. Returns
 * the cancel for the delay.
 */
export function requestReviewAfterWhatsNew(release: string): () => void {
  const timer = setTimeout(() => void askAfterWhatsNew(release), SETTLE_MS);
  return () => clearTimeout(timer);
}

async function askAfterWhatsNew(release: string): Promise<void> {
  try {
    const now = new Date();
    if (!shouldShowRateScreen({ ratedAt: getState(RATE_SCREEN_RATED_KEY), now })) return;
    const state = readState();
    if (!canAsk(state, now)) return;
    await ask(state, now, "whats_new", { release });
  } catch {
    // A rating prompt is never the reason a launch looks broken.
  }
}
