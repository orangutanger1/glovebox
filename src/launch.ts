import { isLocked } from "./paywall/state";
import { LOOK_HREF, WALLED_OFFER_HREF, whatsNewHref } from "./routes";

export type LaunchInput = {
  /** The store's answer; `null` is a store that could not answer. */
  pro: boolean | null;
  grandfathered: boolean;
  /** The launch came from the home-screen menu or a notification tap. */
  fromMenuOrNotification: boolean;
  /** The id of a "What's new" release this install is due, or null. */
  whatsNew: string | null;
  winbackDue: boolean;
  /** The one-time look choice is due (`src/design/lookPrompt.ts`). */
  lookPrompt: boolean;
};

/**
 * Where a finished install's launch goes once the store has answered, or null
 * to stay on the garage. At most one launch interruption.
 *
 * The wall comes first, for a user who has no entitlement and was never
 * promised a free app: both it and the win-back are launch interruptions, and
 * offering a lapsed subscriber "one more go" on top of a screen they cannot get
 * past is two asks stacked on one launch. Asked at launch rather than on every
 * screen because the answer is only ever "yes" here: a purchase made anywhere in
 * the app replaces this route, and a subscription cancelled inside Customer
 * Center keeps its entitlement until the period it was paid for runs out.
 *
 * A launch from the menu or a notification has a destination. The win-back
 * would replace it with a screen the user did not ask for, and its cooldown
 * would then swallow the one chance to show it.
 *
 * "What's new" (and the rate screen after it) before the win-back: news beats
 * an offer.
 */
export function launchRoute(input: LaunchInput): string | null {
  if (isLocked({ isPro: input.pro, grandfathered: input.grandfathered })) {
    return WALLED_OFFER_HREF;
  }
  if (input.fromMenuOrNotification) return null;
  // Before the news: the news on this launch would describe a look the user
  // may be about to leave. What's new stays due and shows on a later launch.
  if (input.lookPrompt) return LOOK_HREF;
  if (input.whatsNew) return whatsNewHref(input.whatsNew);
  if (input.winbackDue) return "/winback";
  return null;
}
