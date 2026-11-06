import {
  canAsk,
  shouldRequestFirstActionReview,
  shouldRequestOnboardingReview,
  MAX_ASKS,
  ASK_WINDOW_DAYS,
  spentAsks,
  shouldShowRateScreen,
  showsProof,
  PROOF_MIN_RATINGS,
  RATE_COOLDOWN_DAYS,
  type ReviewEvent,
} from "../src/review/state";

const NOW = new Date("2026-08-01T12:00:00.000Z");

function daysAgo(n: number): string {
  return new Date(NOW.getTime() - n * 24 * 60 * 60 * 1000).toISOString();
}

function events(...spec: [string, number][]): ReviewEvent[] {
  return spec.map(([kind, age]) => ({ kind, at: daysAgo(age) }));
}

function state(overrides: Partial<{ events: ReviewEvent[]; lastAskedAt: string | null; askCount: number }> = {}) {
  return { events: [], lastAskedAt: null, askCount: 0, ...overrides };
}

test("stops asking after the number of prompts iOS will actually show", () => {
  expect(canAsk(state({ lastAskedAt: daysAgo(1), askCount: 1 }), NOW)).toBe(true);
  expect(canAsk(state({ lastAskedAt: daysAgo(30), askCount: MAX_ASKS }), NOW)).toBe(false);
});

test("the ask count is per year, not per install", () => {
  // iOS's three-per-year quota renews; a count that never reset meant three
  // asks in the first month and silence for the life of the install.
  const renewed = state({ lastAskedAt: daysAgo(ASK_WINDOW_DAYS), askCount: MAX_ASKS });
  expect(spentAsks(renewed, NOW)).toBe(0);
  expect(canAsk(renewed, NOW)).toBe(true);
  expect(spentAsks({ lastAskedAt: daysAgo(ASK_WINDOW_DAYS - 1), askCount: 2 }, NOW)).toBe(2);
  expect(spentAsks({ lastAskedAt: null, askCount: 2 }, NOW)).toBe(0);
});

describe("the subscriber's first-action ask", () => {
  const first = (over: Partial<Parameters<typeof shouldRequestFirstActionReview>[0]> = {}) =>
    ({ ...state(), asked: false, ...over });

  test("asks a subscriber on their first saved record", () => {
    const paid = first({ events: events(["purchase", 0]) });
    expect(shouldRequestFirstActionReview(paid, NOW)).toBe(true);
  });

  test("never asks an install that has not paid", () => {
    expect(shouldRequestFirstActionReview(first({ events: events(["log_service", 0], ["export", 0]) }), NOW)).toBe(false);
  });

  test("is spent once, whatever iOS drew", () => {
    expect(shouldRequestFirstActionReview(first({ events: events(["purchase", 0]), asked: true }), NOW)).toBe(false);
  });

  test("shares the engine's yearly budget", () => {
    const paid = events(["purchase", 0]);
    expect(shouldRequestFirstActionReview(first({ events: paid, lastAskedAt: daysAgo(0), askCount: 1 }), NOW)).toBe(true);
    expect(shouldRequestFirstActionReview(first({ events: paid, lastAskedAt: daysAgo(30), askCount: MAX_ASKS }), NOW)).toBe(false);
    expect(shouldRequestFirstActionReview(first({ events: paid, lastAskedAt: daysAgo(30), askCount: 1 }), NOW)).toBe(true);
  });
});

describe("onboarding ask", () => {
  test("asks once", () => {
    expect(shouldRequestOnboardingReview({ ...state(), asked: false }, NOW)).toBe(true);
    expect(shouldRequestOnboardingReview({ ...state(), asked: true }, NOW)).toBe(false);
  });

  test("respects the yearly budget", () => {
    expect(
      shouldRequestOnboardingReview({ ...state(), lastAskedAt: daysAgo(1), askCount: MAX_ASKS, asked: false }, NOW)
    ).toBe(false);
  });
});

describe("rate screen cooldown", () => {
  test("shown when never tapped", () => {
    expect(shouldShowRateScreen({ ratedAt: null, now: NOW })).toBe(true);
  });

  test("hidden for a year after a tap", () => {
    expect(shouldShowRateScreen({ ratedAt: daysAgo(30), now: NOW })).toBe(false);
    expect(shouldShowRateScreen({ ratedAt: daysAgo(RATE_COOLDOWN_DAYS), now: NOW })).toBe(true);
  });

  test("a clock moved back keeps the cooldown", () => {
    expect(shouldShowRateScreen({ ratedAt: daysAgo(-10), now: NOW })).toBe(false);
  });
});

test("proof only with enough ratings", () => {
  expect(showsProof(null)).toBe(false);
  expect(showsProof({ average: 4.5, count: 16 })).toBe(false);
  expect(showsProof({ average: 4.6, count: PROOF_MIN_RATINGS })).toBe(true);
});
