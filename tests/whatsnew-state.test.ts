import {
  dueRelease,
  shouldShowRateScreen,
  showsProof,
  PROOF_MIN_RATINGS,
  RATE_COOLDOWN_DAYS,
  RELEASES,
  type Release,
} from "../src/whatsnew/state";
import { en } from "../src/i18n/catalog/en";

const NOW = new Date("2026-11-05T12:00:00.000Z");
const R: Release[] = [
  { id: "2026.06", since: "2026-06-01T00:00:00.000Z", items: [] },
  { id: "2026.11", since: "2026-10-25T00:00:00.000Z", items: [] },
];

function daysAgo(n: number): string {
  return new Date(NOW.getTime() - n * 86400000).toISOString();
}

describe("dueRelease", () => {
  test("an install older than the release sees it", () => {
    expect(dueRelease({ releases: R, seen: null, installedAt: "2026-09-01T00:00:00Z" })?.id).toBe("2026.11");
  });

  test("an install that already saw an older release sees the newest", () => {
    expect(dueRelease({ releases: R, seen: "2026.06", installedAt: "2026-05-01T00:00:00Z" })?.id).toBe("2026.11");
  });

  test("shown once", () => {
    expect(dueRelease({ releases: R, seen: "2026.11", installedAt: "2026-09-01T00:00:00Z" })).toBeNull();
  });

  test("an install newer than the release is never told what is new", () => {
    expect(dueRelease({ releases: R, seen: null, installedAt: "2026-10-26T00:00:00Z" })).toBeNull();
  });

  test("no car, no release", () => {
    expect(dueRelease({ releases: R, seen: null, installedAt: null })).toBeNull();
    expect(dueRelease({ releases: R, seen: null, installedAt: "garbage" })).toBeNull();
    expect(dueRelease({ releases: [], seen: null, installedAt: "2026-01-01T00:00:00Z" })).toBeNull();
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

test("every release item has copy", () => {
  for (const release of RELEASES) {
    expect(Number.isFinite(new Date(release.since).getTime())).toBe(true);
    for (const item of release.items) {
      expect(en[`whatsnew.${item}.title`]).toBeDefined();
      expect(en[`whatsnew.${item}.body`]).toBeDefined();
    }
  }
});
