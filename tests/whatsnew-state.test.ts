import { dueRelease, RELEASES, type Release } from "../src/whatsnew/state";
import { en } from "../src/i18n/catalog/en";

const R: Release[] = [
  { id: "2026.06", since: "2026-06-01T00:00:00.000Z", items: [] },
  { id: "2026.11", since: "2026-10-25T00:00:00.000Z", items: [] },
];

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

test("every release item has copy", () => {
  for (const release of RELEASES) {
    expect(Number.isFinite(new Date(release.since).getTime())).toBe(true);
    for (const item of release.items) {
      expect(en[`whatsnew.${item}.title`]).toBeDefined();
      expect(en[`whatsnew.${item}.body`]).toBeDefined();
    }
  }
});
