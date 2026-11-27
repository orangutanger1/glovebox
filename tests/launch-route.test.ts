import { launchRoute, type LaunchInput } from "../src/launch";

const base: LaunchInput = {
  pro: true,
  grandfathered: false,
  fromMenuOrNotification: false,
  whatsNew: null,
  winbackDue: false,
  lookPrompt: false,
};
const route = (over: Partial<LaunchInput>) => launchRoute({ ...base, ...over });

describe("launchRoute", () => {
  test("an unpaid, ungrandfathered install meets the wall", () => {
    expect(route({ pro: false })).toBe("/onboarding/offer?walled=1");
  });

  test("the wall beats a menu launch, news and the win-back", () => {
    expect(
      route({ pro: false, fromMenuOrNotification: true, whatsNew: "2026.11", winbackDue: true })
    ).toBe("/onboarding/offer?walled=1");
  });

  test("a grandfathered install or a store with no answer is never walled", () => {
    expect(route({ pro: false, grandfathered: true })).toBeNull();
    expect(route({ pro: null })).toBeNull();
  });

  test("a launch with a destination is left alone", () => {
    expect(route({ fromMenuOrNotification: true, whatsNew: "2026.11", winbackDue: true })).toBeNull();
  });

  test("news before the win-back", () => {
    expect(route({ whatsNew: "2026.11", winbackDue: true })).toBe("/whatsnew?release=2026.11");
    expect(route({ whatsNew: "a b/c" })).toBe("/whatsnew?release=a%20b%2Fc");
  });

  test("the win-back when due", () => {
    expect(route({ winbackDue: true })).toBe("/winback");
  });

  test("the look prompt comes before news and the win-back", () => {
    expect(route({ lookPrompt: true, whatsNew: "1.3.2.1", winbackDue: true })).toBe("/look");
  });

  test("the wall and a launch with a destination beat the look prompt", () => {
    expect(route({ lookPrompt: true, pro: false })).toBe("/onboarding/offer?walled=1");
    expect(route({ lookPrompt: true, fromMenuOrNotification: true })).toBeNull();
  });

  test("otherwise the garage", () => {
    expect(route({})).toBeNull();
  });
});
