import PostHog, { type PostHogCustomAppProperties } from "posthog-react-native";
import type * as UpdatesModule from "expo-updates";
import { identifyCrashUser } from "../crash";
import { bundleIdentity as readBundleIdentity } from "./bundleIdentity";
import { experimentProperties } from "../experiments";
import { themeProperties } from "../design/theme";
import { sourceProperties } from "../survey/answers";
import type { OnboardingRoute } from "../onboarding/routes";

/**
 * Product analytics, which exists here for exactly one question: where in
 * fifteen onboarding screens does a paid install stop walking?
 *
 * RevenueCat answers "did they pay" and Apple answers "did they install".
 * Neither can say which screen lost them, so a paywall with no subscribers and
 * a flow that drops half its users at the odometer prompt look identical from
 * the outside. That ambiguity is what made the last round of ad analysis
 * unfalsifiable.
 *
 * The client is created lazily and every call is a no-op without a key, so a
 * dev build, a simulator run and a test never post anything and never throw.
 * Nothing in the app should be able to fail because a telemetry call failed.
 *
 * Before reading any of what it emits: the flow these events describe has been
 * rebuilt repeatedly, and the event names did not change when it did, so the
 * stream looks continuous across changes that make it uncomparable. Every such
 * break is recorded in
 * docs/superpowers/specs/2026-08-26-funnel-comparability-register.md, newest
 * last, and anything that moves, merges or removes a screen belongs in it in
 * the same commit.
 */
let client: PostHog | null = null;
let warned = false;

/** Where events go. Overridable for the EU cloud or a self-hosted instance. */
const HOST = process.env.EXPO_PUBLIC_POSTHOG_HOST ?? "https://us.i.posthog.com";

export function initAnalytics(): void {
  if (client) return;
  // A build with a pinned design arm (`redesign-check` in eas.json) is a device
  // check, not a user: its taps would land in the live tests' numbers.
  if (process.env.EXPO_PUBLIC_APP_DESIGN) return;
  const apiKey = process.env.EXPO_PUBLIC_POSTHOG_KEY;
  if (!apiKey) {
    if (!warned && __DEV__) console.warn("EXPO_PUBLIC_POSTHOG_KEY missing, analytics disabled");
    warned = true;
    return;
  }
  client = new PostHog(apiKey, {
    host: HOST,
    // The funnel is the point; page/tap autocapture would bury it in noise and
    // needs the provider component wrapped around the tree.
    captureAppLifecycleEvents: true,
    // Evaluated once, here, and stamped on every event: see `bundleIdentity`
    // for why app properties rather than `register`. Nothing that changes
    // after this line belongs in it — the experiment arm is read in `track`.
    customAppProperties: (native) => ({
      ...native,
      ...bundleIdentity(),
    }),
  });
}

/**
 * Which code bundle the events that follow came from.
 *
 * A native build carries a version and a build number, and PostHog sends both
 * as `$app_version` / `$app_build`. An OTA update replaces the JavaScript
 * inside that same binary and changes neither, so two devices running JS a week
 * and several flow changes apart report identical values. That is why the
 * register's own instruction — segment by update, because the OTA id is the
 * only thing separating two populations on one binary — could not be followed:
 * nothing was sending an OTA id.
 *
 * Passed as app properties rather than registered as super properties, which is
 * what this first shipped as and was wrong. `register` writes through the
 * persisted `props` key, and the SDK fills that same key from disk a moment
 * later when its storage preload resolves (`populateMemoryCache`, per key) —
 * so a value registered in the constructor's tick is overwritten by the
 * previous session's copy, and `Application Opened`, which the SDK captures
 * after that preload, reports the bundle the phone was running last launch.
 * App properties are read off the client on every event, lifecycle ones
 * included, with no storage anywhere in the path.
 *
 * The keys are built in `./bundleIdentity`, shared with the bootstrap entry.
 * `expo-updates` is a native module, so it is read through a guarded require: it is absent under ts-jest, on web, and
 * in a dev client built without it, and none of those may throw here.
 *
 * The cast is the one dishonest line in the file: `PostHogCustomAppProperties`
 * is a closed interface of `$`-prefixed device fields, and these five are not
 * among them. The SDK spreads whatever it is given into every event's
 * properties, so the runtime contract is exactly right and only the published
 * type is narrower than the behaviour.
 */
function bundleIdentity(): PostHogCustomAppProperties {
  try {
    const Updates = require("expo-updates") as typeof UpdatesModule;
    return readBundleIdentity(Updates) as PostHogCustomAppProperties;
  } catch {
    return {};
  }
}

/** The property bag PostHog accepts: flat JSON, one level deep. */
type Props = Parameters<PostHog["capture"]>[1];

const STEP_VIEWED = "onboarding_step_viewed";

/** A screen of the flow arrived on the glass. `quizStep` is its place in the
 *  quiz, null outside it. Repeat views are flagged (see `viewedRoutes`). */
export function trackStepViewed(route: OnboardingRoute, quizStep: number | null): void {
  const first = !viewedRoutes.has(route);
  if (first) viewedRoutes.add(route);
  arrivedAt.set(route, Date.now());
  track(STEP_VIEWED, { route, quiz_step: quizStep, first_view: first });
}

/**
 * Routes whose first view has already been counted, for this process.
 *
 * `onboarding_step_viewed` comes from the shared frame's effect, which re-runs
 * when Back returns the user to a screen they have already seen. Left alone
 * that inflates every step's denominator: one user who walks forward, backs up
 * and walks forward again contributes two views to one screen and makes its
 * drop-off rate look better than it is.
 *
 * The correction lives here and not in the frame because the frame only knows
 * about itself, while the question is about the session. Repeat views are
 * flagged, never dropped: a hesitation is the single most interesting thing a
 * user does in the funnel, and deleting it would leave a hole in the timeline
 * exactly where the answer is.
 */
const viewedRoutes = new Set<string>();

/**
 * When each route was last arrived at, so the event that leaves a screen can
 * say how long it was on the glass.
 *
 * A view and a completion bound a step, and the funnel already had both ends
 * for the six quiz screens and neither for the eleven narrative ones: a page
 * of argument that is read and a page that is skipped past produce the same
 * two rows. The duration is what separates them, and it is only knowable here
 * because this is the one place that sees both ends.
 *
 * Written on every view rather than the first, since a user who walks back and
 * forward is on the screen again and the second visit's duration is its own
 * number. A route with no recorded arrival — an advance from a screen whose
 * view never fired — reports null rather than a duration measured from zero.
 */
const arrivedAt = new Map<string, number>();

function dwellMs(route: string): number | null {
  const since = arrivedAt.get(route);
  return since === undefined ? null : Date.now() - since;
}

/**
 * A screen the user moved forward off.
 *
 * Emitted from the one navigation hook every screen advances through rather
 * than from the screens, for the same reason the view is emitted from the
 * shared frame: a funnel that depends on remembering to instrument a new
 * screen is a funnel that silently develops holes. With this, every step has
 * a matched pair of events and a drop-off rate that does not have to be
 * inferred from the next screen's view count.
 */
export function trackStepAdvanced(route: OnboardingRoute): void {
  track("onboarding_step_advanced", { route, ms: dwellMs(route) });
}

/**
 * A screen the user walked back off, and where they landed.
 *
 * `first_view` already flags the repeat arrival that a Back produces, which
 * says a user hesitated somewhere without saying where they went to resolve
 * it. This is the other half: the screen they left and the screen they went
 * looking at, which is usually the question whose answer they doubted.
 */
export function trackStepBack(route: OnboardingRoute, to: OnboardingRoute | null): void {
  track("onboarding_step_back", { route, to, ms: dwellMs(route) });
}

/**
 * One event. Never throws, never awaits: a screen must not render a spinner
 * because a POST is slow.
 */
export function track(event: string, properties?: Props): void {
  try {
    // The arm is read when the event fires. The client is built before the
    // boot sequence flips the coin, so anything read at construction would
    // say "unassigned" for the whole install. "unassigned" still means the
    // install was never eligible — or the event fired before assignment.
    const props = {
      ...properties,
      ...experimentProperties(),
      // The look on screen and whether the user picked it in Settings. A
      // switcher keeps its assigned `exp_app_design`; drop `theme_override`
      // installs from that read.
      ...themeProperties(),
      // Where the install came from, once the onboarding question is answered.
      ...sourceProperties(),
    };
    // `capture` is declared to return void, but it has handed back a promise
    // across SDK versions. An unhandled rejection from telemetry is still a
    // red box in a dev build and a logged crash report in a release one.
    const pending: unknown = client?.capture(event, props);
    if (pending instanceof Promise) pending.catch(() => {});
  } catch {
    /* telemetry is never load-bearing */
  }
}

/**
 * Every crash the JavaScript side can still describe.
 *
 * In a release build an unhandled JS exception is not a red box, it is
 * `RCTFatal`: the process is killed and the user sees the app close on a tap
 * with no message, which is indistinguishable from a native crash and equally
 * undebuggable from the outside.
 *
 * The event is flushed rather than left in the queue. A queued event is
 * persisted and sent on the next launch, which is enough for a crash the user
 * can walk away from — and worth nothing for a crash at launch, because there
 * is no next launch that gets far enough to flush. Under `expo-updates` a
 * launch-time fatal is worse than a termination: error recovery waits for a
 * remote update, finds none for this runtime version, and calls
 * `ErrorRecovery.crash()`, so the process aborts in under a second with the
 * JavaScript message nowhere in the iOS crash report.
 *
 * The previous handler is called afterwards, always. Swallowing the fatal would
 * leave the app running on a broken state it has already lost track of, which
 * is worse than the crash.
 */
export function reportFatals(): void {
  const utils = globalErrorUtils();
  if (!utils || installed) return;
  installed = true;
  const previous = utils.getGlobalHandler?.();
  utils.setGlobalHandler((error, isFatal) => {
    track("js_error", {
      message: errorField(error, "message") ?? String(error),
      // Truncated: the frames near the throw are the ones that name the bug,
      // and PostHog rejects properties past a size no stack needs.
      stack: (errorField(error, "stack") ?? "").slice(0, 4000),
      fatal: isFatal === true,
    });
    flushNow();
    previous?.(error, isFatal);
  });
}

/**
 * Starts the POST now instead of on the queue's own schedule. There is no
 * awaiting it: the caller is on the way to a terminated process, and the
 * network call either wins that race or does not.
 */
export function flushNow(): void {
  try {
    const pending: unknown = client?.flush();
    if (pending instanceof Promise) pending.catch(() => {});
  } catch {
    /* telemetry is never load-bearing */
  }
}

type ErrorUtilsLike = {
  getGlobalHandler?: () => ((error: unknown, isFatal?: boolean) => void) | undefined;
  setGlobalHandler: (handler: (error: unknown, isFatal?: boolean) => void) => void;
};

/**
 * React Native's own crash hook, which is a global rather than a module and is
 * absent under the test renderer and on web. Narrowed rather than asserted:
 * what is thrown at this boundary is by definition whatever went wrong.
 */
function globalErrorUtils(): ErrorUtilsLike | null {
  const utils: unknown = Reflect.get(globalThis, "ErrorUtils");
  if (!utils || typeof utils !== "object") return null;
  const set: unknown = Reflect.get(utils, "setGlobalHandler");
  if (typeof set !== "function") return null;
  const get: unknown = Reflect.get(utils, "getGlobalHandler");
  return {
    setGlobalHandler: (handler) => void set.call(utils, handler),
    getGlobalHandler:
      typeof get === "function"
        ? () => {
            const previous: unknown = get.call(utils);
            // Checked as callable; its parameter list is React Native's, not
            // something this file can prove.
            return typeof previous === "function"
              ? (previous as (error: unknown, isFatal?: boolean) => void)
              : undefined;
          }
        : undefined,
  };
}

/** A string field off a thrown value, when the thrown value has one. */
function errorField(error: unknown, field: "message" | "stack"): string | undefined {
  if (!error || typeof error !== "object") return undefined;
  const value: unknown = Reflect.get(error, field);
  return typeof value === "string" ? value : undefined;
}

let installed = false;

/**
 * The longest string the quiz's chips can produce. Anything longer did not
 * come from a chip, so it is not an enum and must not be sent.
 */
const MAX_ENUM_LENGTH = 32;

/**
 * A quiz answer, as the closed set of choices it was tapped from.
 *
 * The quiz is the only part of onboarding whose content is worth correlating
 * with revenue: whether the users who pay are the ones who said they track
 * receipts, or the ones worried about surprise bills, decides which promise
 * the paywall should lead with. So the chip values themselves go out — they
 * are a fixed vocabulary, not text.
 *
 * What does not go out is anything long enough to be typed. Multi-select
 * arrives sorted and joined so a combination is one comparable value instead
 * of an array that no funnel query can group by, with the count alongside it
 * because "how many worries did they pick" is a different question from
 * "which ones".
 */
export function trackQuizAnswer(
  route: OnboardingRoute,
  answer: Record<string, string | number | boolean | string[]>
): void {
  const properties: NonNullable<Props> = { route };
  for (const [key, value] of Object.entries(answer)) {
    if (typeof value === "number" || typeof value === "boolean") {
      properties[`answer_${key}`] = value;
      continue;
    }
    // Single-select goes through the same path as multi-select: one value
    // sorted and joined is itself, so there is one place where a string can
    // be too long to have come from a chip and one place that shortens it.
    const chosen = typeof value === "string" ? [value] : value;
    properties[`answer_${key}`] = chosen
      .map((choice) => (choice.length > MAX_ENUM_LENGTH ? "other" : choice))
      .sort()
      .join("|");
    if (typeof value !== "string") properties[`answer_${key}_count`] = value.length;
  }
  track("quiz_answered", properties);
}

/**
 * What the user did with the notification prompt.
 *
 * `deferred` is the one that matters and the one the OS cannot report: a user
 * who backed past the ask without answering it never reaches the system
 * dialog, so iOS records nothing and the reminder feature — the whole reason
 * the app is worth paying for — is silently off for them.
 */
export function trackNotificationPermission(
  outcome: NotificationPermissionOutcome,
  context?: NotificationPermissionContext
): void {
  track("notification_permission", { outcome, ...context });
}

/**
 * `unavailable`: the OS call itself failed, so there is no answer to report.
 * Not a denial; the app works without notifications.
 */
export type NotificationPermissionOutcome = "granted" | "denied" | "deferred" | "unavailable";

/**
 * Where the ask happened and whether iOS showed its dialog for it.
 *
 * `prompted: false` is an outcome read from iOS rather than given on this tap:
 * permission was already granted, or iOS holds a denial it will not ask about
 * again. Those used to send nothing, so an install that had already decided
 * looked like one that never reached the ask. Events before this field have no
 * `source` and all came from onboarding, prompted or not recorded.
 */
export type NotificationPermissionContext = {
  source: "onboarding" | "settings";
  prompted?: boolean;
};

/**
 * A moment in the vehicle form, with no trace of what was typed.
 *
 * Year, make, model and odometer are four free-text fields in the middle of
 * the flow and the most likely place to lose someone. `focused` says the field
 * was reached, `invalid` that what they wrote was rejected, `skipped` that
 * they moved on without it — enough to find the field that stops people
 * without ever learning that they drive a 2012 Civic.
 */
export function trackVehicleEntry(
  field: "year" | "make" | "model" | "odometer",
  event: "focused" | "invalid" | "skipped"
): void {
  track("vehicle_entry", { field, event });
}

/**
 * A Continue the flow refused, and why.
 *
 * Every gated screen in onboarding greys its button out until the question is
 * answered, and a greyed button that is tapped and abandoned used to leave no
 * trace at all: the funnel saw a step view and then nothing, which is the same
 * row a user who never touched the screen produces. That blind spot is the
 * expensive one. The vehicle screen's validation loop — forty refused taps
 * from one device in 112 seconds, and no second question ever reached — was
 * only visible because that screen happened to emit `year:invalid` on every
 * refusal. Nothing else in the quiz did.
 *
 * `reason` is a fixed vocabulary owned by the screen, never user text, so the
 * question "which gate is people walking into" is one group-by. Repeats are
 * deliberately not collapsed: the count on one device in one session is the
 * signal, exactly as it was for the vehicle field.
 */
export function trackStepBlocked(route: OnboardingRoute, reason: string): void {
  track("onboarding_step_blocked", { route, reason });
}

/**
 * Joins this device's PostHog timeline (and the crash reporter's) to an
 * identity. Without it the two datasets cannot be joined at all: PostHog would
 * key on its own anonymous id while revenue, the Apple Search Ads campaign and
 * the keyword all hang off RevenueCat's app user id. The same id on Sentry is
 * what joins an issue to the person's funnel timeline.
 */
export function identify(id: string): void {
  if (!client) return;
  client.identify(id);
  identifyCrashUser(id);
}
