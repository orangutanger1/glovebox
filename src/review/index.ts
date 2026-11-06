import { DAY_MS } from "../time";
import { track } from "../analytics";
import { getDb } from "../db/client";
import { getState, setState } from "../db/state";
import { Linking } from "react-native";
import {
  canAsk,
  shouldRequestFirstActionReview,
  shouldRequestOnboardingReview,
  spentAsks,
  REVIEW_LAST_ASKED_KEY,
  REVIEW_ASK_COUNT_KEY,
  REVIEW_FIRST_ACTION_KEY,
  REVIEW_ONBOARDING_KEY,
  type ReviewEvent,
  type ReviewEventKind,
} from "./state";

/** The App Store's own review page for Wrenchy, with the compose sheet open. */
export const WRITE_REVIEW_URL = "https://apps.apple.com/app/id6797103341?action=write-review";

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
 * Notes something the user did. Only `purchase` decides anything now (it gates
 * the first-record ask); the rest are kept for when a score comes back.
 *
 * Cheap and silent by design: this sits on the success path of the core
 * actions, so it must never be the reason logging a service fails.
 */
export function recordReviewEvent(kind: ReviewEventKind): void {
  try {
    getDb().runSync("INSERT INTO review_events (kind, at) VALUES (?, ?)", [
      kind,
      new Date().toISOString(),
    ]);
  } catch {
    // Happiness tracking is not worth an error dialog.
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
 * Call it once the record is committed, deferred past the navigation so
 * StoreKit presents onto a screen that has settled.
 *
 * The flag is set the moment the decision is yes, before StoreKit is asked,
 * so two saves in quick succession cannot spend the moment twice. An install
 * that has not paid keeps the flag clear: the purchase may come later, and the
 * first save after it is still the first that counts.
 */
export async function requestReviewAfterLog(): Promise<void> {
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
 * before the paywall. Flag set before StoreKit is asked, as with the
 * first-action ask.
 */
export async function requestReviewInOnboarding(): Promise<void> {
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

/** Which rule decided to ask. Sent with every `review_prompt`. ("launch" and
 *  "happiness" are retired; older events still carry them.) */
type ReviewTrigger = "onboarding" | "first_log" | "rate_screen";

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
 * The rate screen's Rate button: the in-app sheet while the year's budget
 * lasts, the App Store's review page once it is spent.
 *
 * The tap is the user asking to rate, so something must happen. iOS draws
 * nothing for a fourth ask in a year and says nothing about it, which on a
 * button the user just pressed reads as broken. Past the budget, or if
 * StoreKit cannot show a prompt or throws, the review page in the App Store
 * opens instead. Returns which one it used.
 */
export async function rateFromScreen(release: string): Promise<"sheet" | "store"> {
  try {
    const state = readState();
    const now = new Date();
    if (canAsk(state, now)) {
      const outcome = await ask(state, now, "rate_screen", { release });
      if (outcome === "requested") return "sheet";
    }
  } catch {
    // Fall through to the store page.
  }
  await openWriteReview();
  return "store";
}

/** The App Store's write-a-review page. Never throws. */
export async function openWriteReview(): Promise<void> {
  try {
    await Linking.openURL(WRITE_REVIEW_URL);
  } catch {
    // No handler, nothing to do.
  }
}
