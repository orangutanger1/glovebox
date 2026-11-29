import { setImmediate as yieldToEventLoop } from "node:timers/promises";
import type * as AnalyticsModule from "../src/analytics";
import type * as NavModule from "../src/onboarding/nav";

/**
 * The funnel's instrumentation, graded on the four things that would make it
 * worse than no instrumentation at all: an event that crashes a screen, an
 * event that leaks what the user typed, a step count inflated by the Back
 * button, and a completion that cannot say whether anyone paid.
 */
type Analytics = typeof AnalyticsModule;
type Nav = typeof NavModule;

// `__DEV__` is a Metro global. The analytics module reads it on the path where
// no key is configured, which is the path the first test exercises.
(globalThis as { __DEV__?: boolean }).__DEV__ = false;

// Prefixed `mock` so the hoisted module factories below are allowed to close
// over them. `unknown` rather than `void` as the return type because one test
// makes capture hand back a rejected promise.
const mockCapture = jest.fn<unknown, [string, Record<string, unknown>?]>();
const mockIdentify = jest.fn();
const mockReplace = jest.fn();
const mockPush = jest.fn();
const mockFlush = jest.fn();

/**
 * The options the client was constructed with. The bundle identity is passed
 * as `customAppProperties`, which the SDK reads for every event it sends —
 * so what this holds is what every event will carry.
 */
type AppProps = Record<string, unknown>;
let constructedWith: { customAppProperties?: (native: AppProps) => AppProps } | undefined;

jest.mock("posthog-react-native", () => ({
  __esModule: true,
  default: class {
    capture = mockCapture;
    identify = mockIdentify;
    flush = mockFlush;
    constructor(_key: string, options: { customAppProperties?: (n: AppProps) => AppProps }) {
      constructedWith = options;
    }
  },
}));

// The native module the bundle identity is read from. Mutable, so one test can
// be a device running an OTA and the next the bundle inside the binary.
const mockUpdates = {
  updateId: null as string | null,
  isEmbeddedLaunch: true,
  channel: null as string | null,
  runtimeVersion: null as string | null,
  createdAt: null as Date | null,
};

jest.mock("expo-updates", () => mockUpdates);

// The experiment bag rides beside the bundle identity on every event. Mutable
// so one test is an unassigned install and the next is in an arm.
/** Empty by default — as if no experiment were registered — so every event
 *  assertion below stays exact. The experiment test sets its own. */
let mockExperiments: Record<string, string> = {};
jest.mock("../src/experiments", () => ({
  experimentProperties: () => mockExperiments,
  getVariant: () => null,
}));

// The look on screen and whether the user picked it. Empty by default, like
// the arm, so the exact event assertions below stay exact.
let mockTheme: Record<string, unknown> = {};
jest.mock("../src/design/theme", () => ({ themeProperties: () => mockTheme }));

// The onboarding source answer, stamped the same way as the experiment arm.
let mockSource: Record<string, string> = {};
jest.mock("../src/survey/answers", () => ({
  sourceProperties: () => mockSource,
}));


jest.mock("expo-router", () => ({ useRouter: () => ({ replace: mockReplace, push: mockPush }) }));

// `../src/onboarding` reaches expo-sqlite through the db client. Finishing
// onboarding is about the event and the navigation, not about the row.
jest.mock("../src/onboarding", () => ({
  completeOnboarding: jest.fn(),
  setOnboardingStep: jest.fn(),
}));

// Same reason: the grandfathering flag is a row in `app_state`, and where a
// declining user lands is what is under test, not how the flag is stored.
let mockGrandfathered = false;
jest.mock("../src/paywall", () => ({ isGrandfathered: () => mockGrandfathered }));
// `useFinish` clears the unfinished-onboarding nudges. The real module reaches
// expo-notifications, which is ESM and has no place in the logic project.
jest.mock("../src/onboarding/nudges", () => ({ cancelOnboardingNudges: async () => {} }));

// `useFinish` is a hook only so it can reach the router; the callback it
// returns is what carries the event. Memoisation is not what is under test,
// and calling a hook outside a render needs the dispatcher stubbed.
jest.mock("react", () => ({ useCallback: <T,>(fn: T): T => fn }));

/**
 * A fresh copy of the module, because both things it remembers — the client and
 * the set of routes already seen — are module state a second test must not
 * inherit.
 */
function load(apiKey?: string): Analytics {
  if (apiKey) process.env.EXPO_PUBLIC_POSTHOG_KEY = apiKey;
  else delete process.env.EXPO_PUBLIC_POSTHOG_KEY;
  let analytics!: Analytics;
  jest.isolateModules(() => {
    analytics = require("../src/analytics") as Analytics;
  });
  analytics.initAnalytics();
  return analytics;
}

/** The one event sent, for the tests that expect exactly one. */
function onlyEvent(): { event: string; properties: Record<string, unknown> } {
  expect(mockCapture).toHaveBeenCalledTimes(1);
  const [event, properties] = mockCapture.mock.calls[0];
  expect(properties).toBeDefined();
  return { event, properties: properties ?? {} };
}

beforeEach(() => {
  mockCapture.mockReset();
  mockReplace.mockReset();
  mockPush.mockReset();
  mockFlush.mockReset();
  constructedWith = undefined;
  mockUpdates.updateId = null;
  mockUpdates.isEmbeddedLaunch = true;
  mockUpdates.channel = null;
  mockUpdates.runtimeVersion = null;
  mockUpdates.createdAt = null;
});

/** What the SDK would stamp on every event, given the device's own values. */
function appProperties(native: AppProps = {}): AppProps {
  expect(constructedWith?.customAppProperties).toBeInstanceOf(Function);
  return constructedWith?.customAppProperties?.(native) ?? {};
}

test("every helper is a no-op without a key rather than a crash", () => {
  const analytics = load();

  expect(() => {
    analytics.trackStepViewed("welcome", null);
    analytics.trackQuizAnswer("drive", { drive: "high" });
    analytics.trackNotificationPermission("deferred");
    analytics.trackVehicleEntry("odometer", "skipped");
  }).not.toThrow();

  expect(mockCapture).not.toHaveBeenCalled();
  expect(constructedWith).toBeUndefined();
});

test("every event carries the update id that separates two populations on one binary", () => {
  mockUpdates.updateId = "01a0416c-2b7d-4f1e-9c3a-6d5e8f0a1b2c";
  mockUpdates.isEmbeddedLaunch = false;
  mockUpdates.channel = "production";
  mockUpdates.runtimeVersion = "1.1.0";
  mockUpdates.createdAt = new Date("2026-08-26T12:00:00.000Z");

  load("phc_test");

  // App properties rather than registered super properties: `register` writes
  // through the persisted `props` key that the SDK's own storage preload fills
  // from disk a moment later, so the previous session's copy wins and
  // Application Opened — captured after that preload, and the event any
  // population split has to be keyed on — reports last launch's bundle.
  expect(appProperties({ $app_version: "1.1.0", $app_build: "17" })).toEqual({
    $app_version: "1.1.0",
    $app_build: "17",
    ota_update_id: "01a0416c-2b7d-4f1e-9c3a-6d5e8f0a1b2c",
    ota_is_embedded: false,
    ota_channel: "production",
    ota_runtime_version: "1.1.0",
    ota_created_at: "2026-08-26T12:00:00.000Z",
  });
});

test("the bundle shipped inside the binary reports an id of its own, not a null", () => {
  // A null would be indistinguishable from a property that was never sent,
  // which is the ambiguity the whole change exists to remove.
  load("phc_test");

  expect(appProperties()).toMatchObject({
    ota_update_id: "embedded",
    ota_is_embedded: true,
  });
});

test("the experiment arm is read when the event fires, not when the client was built", () => {
  // The SDK evaluates `customAppProperties` once, in its constructor, and
  // stamps that snapshot on every event. The client is built before the boot
  // sequence flips the coin, so an arm read there is "unassigned" forever.
  // The arm has to be read per event, from `track`.
  try {
    const analytics = load("phc_test");
    mockExperiments = { exp_onboarding_symptoms: "no_symptoms" };
    analytics.track("paywall_shown", { offering: "current" });

    expect(mockCapture).toHaveBeenCalledWith("paywall_shown", {
      offering: "current",
      exp_onboarding_symptoms: "no_symptoms",
    });
    expect(appProperties()).not.toHaveProperty("exp_onboarding_symptoms");
  } finally {
    mockExperiments = {};
  }
});

test("the look on screen and a Settings switch ride on every event beside the assigned arm", () => {
  // A user who switched looks keeps their assigned `exp_app_design`; the
  // `theme_override` flag is what lets the read leave them out.
  try {
    const analytics = load("phc_test");
    mockExperiments = { exp_app_design: "classic" };
    mockTheme = { theme: "redesign", theme_override: true };
    analytics.track("service_logged");

    expect(mockCapture).toHaveBeenCalledWith("service_logged", {
      exp_app_design: "classic",
      theme: "redesign",
      theme_override: true,
    });
  } finally {
    mockExperiments = {};
    mockTheme = {};
  }
});

test("where the install came from is read when the event fires", () => {
  // Answered near the end of onboarding, so every event before it says
  // "unanswered" and every event after it carries the answer.
  try {
    const analytics = load("phc_test");
    mockSource = { heard_from: "tiktok" };
    analytics.track("paywall_shown", { offering: "current" });

    expect(mockCapture).toHaveBeenCalledWith("paywall_shown", {
      offering: "current",
      heard_from: "tiktok",
    });
  } finally {
    mockSource = {};
  }
});

test("an expo-updates that cannot answer costs the identity, not the launch", () => {
  // The dev client, the web build and this runtime all reach the guarded read
  // and find nothing behind it. The device's own properties must still arrive.
  Object.defineProperty(mockUpdates, "updateId", {
    configurable: true,
    get() {
      throw new Error("Cannot find native module 'ExpoUpdates'");
    },
  });

  try {
    expect(() => load("phc_test")).not.toThrow();
    expect(appProperties({ $app_version: "1.1.0" })).toEqual({
      $app_version: "1.1.0",
    });
  } finally {
    Object.defineProperty(mockUpdates, "updateId", { configurable: true, writable: true, value: null });
  }
});

test("a client that throws on capture takes nothing down with it", () => {
  const analytics = load("phc_test");
  mockCapture.mockImplementation(() => {
    throw new Error("posthog exploded");
  });

  expect(() => {
    analytics.trackStepViewed("welcome", null);
    analytics.trackQuizAnswer("drive", { drive: "high", worries: ["bills"] });
    analytics.trackNotificationPermission("granted");
    analytics.trackVehicleEntry("make", "invalid");
  }).not.toThrow();
});

test("a capture that rejects never surfaces as an unhandled rejection", async () => {
  const analytics = load("phc_test");
  const unhandled: unknown[] = [];
  const onUnhandled = (reason: unknown) => unhandled.push(reason);
  process.on("unhandledRejection", onUnhandled);
  mockCapture.mockImplementation(() => Promise.reject(new Error("network down")));

  expect(() => analytics.trackNotificationPermission("denied")).not.toThrow();
  await yieldToEventLoop();
  process.off("unhandledRejection", onUnhandled);

  expect(unhandled).toEqual([]);
});

test("the second view of a route is marked as a repeat instead of vanishing", () => {
  const analytics = load("phc_test");

  analytics.trackStepViewed("vehicle", 3);
  analytics.trackStepViewed("odometer", 4);
  // Back, then forward again.
  analytics.trackStepViewed("vehicle", 3);

  expect(mockCapture.mock.calls).toEqual([
    ["onboarding_step_viewed", { route: "vehicle", quiz_step: 3, first_view: true }],
    ["onboarding_step_viewed", { route: "odometer", quiz_step: 4, first_view: true }],
    ["onboarding_step_viewed", { route: "vehicle", quiz_step: 3, first_view: false }],
  ]);
});

test("the repeat flag covers an app session, so a relaunch starts clean", () => {
  load("phc_test").trackStepViewed("welcome", null);
  expect(onlyEvent().properties.first_view).toBe(true);

  mockCapture.mockReset();
  load("phc_test").trackStepViewed("welcome", null);
  expect(onlyEvent().properties.first_view).toBe(true);
});

test("other events are not given a first_view flag", () => {
  load("phc_test").track("paywall_shown", { offering: "current" });
  expect(onlyEvent()).toEqual({ event: "paywall_shown", properties: { offering: "current" } });
});

test("a quiz answer goes out as the choices it was tapped from", () => {
  load("phc_test").trackQuizAnswer("worry", {
    drive: "high",
    worries: ["upsell", "bills"],
    reminders: true,
    cars: 2,
  });

  expect(onlyEvent()).toEqual({
    event: "quiz_answered",
    properties: {
      route: "worry",
      answer_drive: "high",
      // Sorted, so the same pair tapped in either order is one value a funnel
      // query can group by.
      answer_worries: "bills|upsell",
      answer_worries_count: 2,
      answer_reminders: true,
      answer_cars: 2,
    },
  });
});

test("an answer long enough to have been typed is replaced, not sent", () => {
  const typed = "my 2012 Honda Civic with the dented bumper";
  load("phc_test").trackQuizAnswer("service", { service: typed, worries: [typed] });

  const { properties } = onlyEvent();
  expect(properties).toEqual({
    route: "service",
    answer_service: "other",
    answer_worries: "other",
    answer_worries_count: 1,
  });
  expect(JSON.stringify(properties)).not.toContain("Honda");
});

test("the notification outcome is the whole event", () => {
  load("phc_test").trackNotificationPermission("deferred");
  expect(onlyEvent()).toEqual({
    event: "notification_permission",
    properties: { outcome: "deferred" },
  });
});

test("the notification event names where it was asked and whether iOS asked", () => {
  load("phc_test").trackNotificationPermission("granted", { source: "settings", prompted: false });
  expect(onlyEvent()).toEqual({
    event: "notification_permission",
    properties: { outcome: "granted", source: "settings", prompted: false },
  });
});

test("a vehicle entry event carries the field and what happened, never a value", () => {
  const analytics = load("phc_test");
  analytics.trackVehicleEntry("make", "focused");
  analytics.trackVehicleEntry("odometer", "skipped");

  expect(mockCapture.mock.calls).toEqual([
    ["vehicle_entry", { field: "make", event: "focused" }],
    ["vehicle_entry", { field: "odometer", event: "skipped" }],
  ]);
});

/**
 * The other end of every step. A view alone cannot tell a screen that was read
 * from one that was tapped past, and cannot say where a user who walked back
 * went looking.
 */
describe("leaving a step", () => {
  test("advancing reports the screen and how long it was on the glass", () => {
    const analytics = load("phc_test");
    analytics.trackStepViewed("cost", null);
    analytics.trackStepAdvanced("cost");

    const [event, properties] = mockCapture.mock.calls[1];
    expect(event).toBe("onboarding_step_advanced");
    expect(properties?.route).toBe("cost");
    expect(typeof properties?.ms).toBe("number");
    expect(properties?.ms as number).toBeGreaterThanOrEqual(0);
  });

  // A screen advanced off without a view recorded — a deep link, or a screen
  // outside the frame — reports no duration rather than one measured from the
  // epoch, which would land in every average as a fifty-six year dwell.
  test("a step with no recorded arrival reports no duration", () => {
    const analytics = load("phc_test");
    analytics.trackStepAdvanced("welcome");
    expect(onlyEvent()).toEqual({
      event: "onboarding_step_advanced",
      properties: { route: "welcome", ms: null },
    });
  });

  test("going back names the screen left and the screen landed on", () => {
    const analytics = load("phc_test");
    analytics.trackStepBack("odometer", "vehicle");

    const { event, properties } = onlyEvent();
    expect(event).toBe("onboarding_step_back");
    expect(properties.route).toBe("odometer");
    expect(properties.to).toBe("vehicle");
  });

  // The forward hook is the only path forward, so it is where the funnel's
  // forward half has to come from: a screen added later is instrumented by
  // using the hook it already has to use.
  test("the advance hook emits the step it left", () => {
    process.env.EXPO_PUBLIC_POSTHOG_KEY = "phc_test";
    jest.isolateModules(() => {
      const analytics = require("../src/analytics") as Analytics;
      analytics.initAnalytics();
      const nav = require("../src/onboarding/nav") as Nav;
      nav.useAdvance("welcome")();
    });

    expect(mockCapture.mock.calls[0][0]).toBe("onboarding_step_advanced");
    expect(mockCapture.mock.calls[0][1]?.route).toBe("welcome");
  });
});

/** The exit reason is the addition the revenue question depends on. */
describe("finishing onboarding", () => {
  const finish = (exit: "paid" | "restored" | "free") => {
    process.env.EXPO_PUBLIC_POSTHOG_KEY = "phc_test";
    jest.isolateModules(() => {
      const analytics = require("../src/analytics") as Analytics;
      analytics.initAnalytics();
      const nav = require("../src/onboarding/nav") as Nav;
      nav.useFinish()(exit);
    });
  };

  beforeEach(() => {
    mockGrandfathered = false;
  });

  test.each(["paid", "restored", "free"] as const)("%s is reported as the exit", (exit) => {
    finish(exit);
    expect(onlyEvent()).toEqual({ event: "onboarding_completed", properties: { exit } });
  });

  // Where the flow lets go of the user is part of the exit, not a detail of it.
  // `restored` is here because the screen is owed to anyone who now has the
  // subscription, and separate from "paid" because it is not a sale.
  test.each(["paid", "restored"] as const)("%s is owed a screen naming it", (exit) => {
    // A paying exit owes the subscriber a screen naming what they bought and
    // one action to take. The garage is one row in a list.
    finish(exit);
    expect(mockReplace).toHaveBeenCalledWith("/subscribed");
  });

  test("the free exit lands in the garage", () => {
    // The only caller left is a grandfathered decliner: they finished
    // onboarding under a build that promised a free tier, and that promise
    // outlives the build that made it. Everybody else who declines stays on
    // the trial screen, which is the wall now, so the flow never routes them
    // anywhere at all.
    finish("free");
    expect(mockReplace).toHaveBeenCalledWith("/");
  });
});
