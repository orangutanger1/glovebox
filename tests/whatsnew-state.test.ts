import { dueRelease, historyFor, latestFor, NO_RELEASE, RELEASES, unseenItems, type Release } from "../src/whatsnew/state";
import appJson from "../app.json";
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

describe("a release for one look", () => {
  const L: Release[] = [
    { id: "2026.11", since: "2026-10-25T00:00:00.000Z", items: ["a"] },
    { id: "1.3.2.1", since: "2026-11-27T00:00:00.000Z", items: ["c"], look: "classic" },
  ];
  const old = "2026-09-01T00:00:00Z";

  test("is due on that look", () => {
    expect(dueRelease({ releases: L, seen: "2026.11", installedAt: old, look: "classic" })?.id).toBe("1.3.2.1");
  });

  test("the other look still gets the newest release meant for it", () => {
    expect(dueRelease({ releases: L, seen: null, installedAt: old, look: "redesign" })?.id).toBe("2026.11");
  });

  test("the newest release for a look skips the other look's", () => {
    expect(latestFor(L, "redesign")?.id).toBe("2026.11");
    expect(latestFor(L, "classic")?.id).toBe("1.3.2.1");
  });

  test("is never due on the other look, and its items aren't listed there", () => {
    expect(dueRelease({ releases: L, seen: "2026.11", installedAt: old, look: "redesign" })).toBeNull();
    expect(unseenItems({ releases: L, seen: null, installedAt: old, look: "redesign" })).toEqual(["a"]);
    expect(unseenItems({ releases: L, seen: null, installedAt: old, look: "classic" })).toEqual(["c", "a"]);
  });

  test("the update log lists every release for the look, newest first", () => {
    expect(historyFor(L, "classic").map((r) => r.id)).toEqual(["1.3.2.1", "2026.11"]);
    expect(historyFor(L, "redesign").map((r) => r.id)).toEqual(["2026.11"]);
  });
});

test("1.3.2.1 announces Classic's new features to Classic only", () => {
  const r = RELEASES.find((x) => x.id === "1.3.2.1");
  expect(r?.look).toBe("classic");
  expect(r?.items).toEqual(["classicToday", "classicPlan"]);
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

describe("unseenItems", () => {
  const Rs: Release[] = [
    { id: "a", since: "2026-06-01T00:00:00.000Z", items: ["x"] },
    { id: "b", since: "2026-10-25T00:00:00.000Z", items: ["y", "z"] },
    { id: "c", since: "2026-11-23T00:00:00.000Z", items: ["w"] },
  ];

  test("an install that missed two releases hears about both, newest first", () => {
    expect(unseenItems({ releases: Rs, seen: "a", installedAt: "2026-05-01T00:00:00Z" })).toEqual(["w", "y", "z"]);
  });

  test("a release from before the install is not news", () => {
    expect(unseenItems({ releases: Rs, seen: null, installedAt: "2026-11-01T00:00:00Z" })).toEqual(["w"]);
  });

  test("nothing past the newest seen release", () => {
    expect(unseenItems({ releases: Rs, seen: "c", installedAt: "2026-05-01T00:00:00Z" })).toEqual([]);
    expect(unseenItems({ releases: Rs, seen: null, installedAt: null })).toEqual([]);
  });

  test("capped at five", () => {
    const many: Release[] = [{ id: "m", since: "2026-11-23T00:00:00.000Z", items: ["1", "2", "3", "4", "5", "6"] }];
    expect(unseenItems({ releases: many, seen: null, installedAt: "2026-01-01T00:00:00Z" })).toHaveLength(5);
  });
});

// A version bump has to decide what users are told: a "What's new" entry, or a
// line in NO_RELEASE saying there is nothing to announce.
test("the app version has a What's new release or is marked as having none", () => {
  const version = (appJson as { expo: { version: string } }).expo.version;
  const ids = RELEASES.map((r) => r.id);
  expect(ids.includes(version) || NO_RELEASE.includes(version)).toBe(true);
});

test("release ids are unique and in shipping order", () => {
  const ids = RELEASES.map((r) => r.id);
  expect(new Set(ids).size).toBe(ids.length);
  const times = RELEASES.map((r) => new Date(r.since).getTime());
  expect([...times].sort((a, b) => a - b)).toEqual(times);
});
