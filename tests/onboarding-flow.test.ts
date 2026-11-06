import { nextRoute, previousRoute, quizStep, resumeRoute } from "../src/onboarding/flow";
import { FLOW, QUIZ, isOnboardingRoute } from "../src/onboarding/routes";

test("the flow is a single chain with a start and an end", () => {
  expect(previousRoute("welcome")).toBeNull();
  expect(nextRoute("offer")).toBeNull();

  const walked = ["welcome"];
  let at = nextRoute("welcome");
  while (at) {
    walked.push(at);
    at = nextRoute(at);
  }
  expect(walked).toEqual([...FLOW]);
});

test("back steps over analyzing, which advances itself", () => {
  // Landing on it from the screen after would push the user straight forward
  // again and make the screen before it unreachable.
  expect(previousRoute("compare")).toBe("source");
  expect(previousRoute("analyzing")).toBe("source");
});

test("the source question sits between the last quiz question and the loader", () => {
  expect(nextRoute("worry")).toBe("source");
  expect(nextRoute("source")).toBe("analyzing");
  expect(QUIZ).not.toContain("source");
});

test("every quiz screen is numbered and no other screen is", () => {
  expect(QUIZ.map((route) => quizStep(route)?.step)).toEqual([1, 2, 3, 4, 5, 6]);
  for (const route of FLOW) {
    if (QUIZ.includes(route)) expect(quizStep(route)?.total).toBe(QUIZ.length);
    else expect(quizStep(route)).toBeNull();
  }
});

test("the odometer follows the car directly", () => {
  // `body` sat here and asked for a body style nothing downstream read. It was
  // cut rather than repaired: a question the product does not consume cannot be
  // made to earn a screen by restyling it.
  expect(FLOW).not.toContain("body");
  expect(nextRoute("vehicle")).toBe("odometer");
  expect(previousRoute("odometer")).toBe("vehicle");
});

test("the quiz is six questions and the odometer is the second", () => {
  expect(QUIZ).toHaveLength(6);
  expect(quizStep("odometer")).toEqual({ step: 2, total: 6 });
});

test("the flow ends on the second ask, with no free door after it", () => {
  // The order is the conversion argument: a free start printed anywhere in the
  // flow is taken by everyone who would otherwise have paid, and it was last
  // printed on a whole screen of its own after both asks.
  expect(FLOW[FLOW.length - 1]).toBe("offer");
  expect(FLOW).not.toContain("free");
  expect(FLOW.indexOf("offer")).toBeGreaterThan(FLOW.indexOf("paywall"));
});

test("the notification ask comes before the screens a user drops out of", () => {
  // It used to sit immediately before the paywall, which covered exactly one
  // exit. Then it moved to just after the computed result, which still left
  // the whole quiz in front of it — and the quiz is where an abandoned flow is
  // abandoned. It now sits two questions in, which is the earliest point at
  // which the app knows the car it would be sending reminders about.
  expect(nextRoute("odometer")).toBe("notify");
  expect(nextRoute("notify")).toBe("drive");
  for (const later of [
    "drive",
    "service",
    "tracking",
    "worry",
    "reviews",
    "paywall",
    "offer",
  ] as const) {
    expect(FLOW.indexOf("notify")).toBeLessThan(FLOW.indexOf(later));
  }
  // Not before the car exists. "allow notifications?" with no vehicle behind it
  // is the context-free ask opt-in collapses on.
  expect(FLOW.indexOf("notify")).toBeGreaterThan(FLOW.indexOf("vehicle"));
  // It is not one of the six questions, however deep into them it sits.
  expect(QUIZ).not.toContain("notify");
  expect(quizStep("notify")).toBeNull();
  // The loader goes straight to the comparison: no payoff page, no pain beat.
  expect(nextRoute("analyzing")).toBe("compare");
});

test("a resume point from a version that shipped different screens still lands somewhere", () => {
  expect(resumeRoute("ready")).toBe("analyzing");
  expect(resumeRoute("reminders")).toBe("notify");
  // The plan screen was split: its notification ask is now "notify", its
  // schedule folded into the paywall. Both old resume points still land.
  expect(resumeRoute("plan")).toBe("notify");
  expect(resumeRoute("features")).toBe("paywall");
  // Parked on the free landing by an older build: the trial is the last thing
  // left worth asking, and declining it now ends the flow.
  expect(resumeRoute("free")).toBe("offer");
  expect(resumeRoute("intro")).toBe("vehicle");
  expect(resumeRoute("a-screen-that-never-existed")).toBe("welcome");
  expect(resumeRoute(null)).toBe("welcome");
  expect(resumeRoute("compare")).toBe("compare");
});

test("the flow introduces itself before it interrogates", () => {
  // The name is asked once, before the quiz, and it is not one of the six
  // questions — a counter over "what should we call you?" makes an
  // introduction feel like question zero.
  expect(nextRoute("welcome")).toBe("name");
  expect(nextRoute("name")).toBe("vehicle");
  expect(QUIZ).not.toContain("name");
  expect(quizStep("name")).toBeNull();
});

test("the two statistic screens are not back to back", () => {
  // "cost" follows the last-service question it is about and is not one of
  // the six questions; "compare" stays at the end of the story. Side by side
  // they read as a slide deck.
  expect(nextRoute("service")).toBe("cost");
  expect(nextRoute("cost")).toBe("tracking");
  expect(quizStep("cost")).toBeNull();
  expect(nextRoute("compare")).toBe("reviews");
});

test("route names are checked, not assumed", () => {
  expect(isOnboardingRoute("paywall")).toBe(true);
  expect(isOnboardingRoute("garage")).toBe(false);
});

test("the deleted screens are gone from the flow", () => {
  // The pain beat ("symptoms", "help") and the payoff page ("schedule"), hidden
  // since the onboarding experiments ended on 2026-10-01 and then deleted.
  for (const r of ["schedule", "symptoms", "help"]) expect(isOnboardingRoute(r)).toBe(false);  // The order every install walked while they were hidden.
  expect([...FLOW]).toEqual([
    "welcome", "name", "vehicle", "odometer", "notify", "drive", "service", "cost",
    "tracking", "worry", "source", "analyzing", "compare", "reviews", "paywall", "offer",
  ]);
});

test("back walks the same path forward does, stepping over the loader", () => {
  const walked: string[] = ["offer"];
  let at = previousRoute("offer");
  while (at) {
    walked.push(at);
    at = previousRoute(at);
  }
  expect(walked).toEqual(FLOW.filter((r) => r !== "analyzing").reverse());
  expect(previousRoute("reviews")).toBe("compare");
});

/**
 * Every step an install can have persisted, and where it resumed before the
 * hidden screens were deleted. Captured from the build that still had them in
 * FLOW behind HIDDEN; an install parked on any of these must land on the same
 * screen now.
 */
const RESUMED_BEFORE_DELETION: Record<string, string> = {
  welcome: "welcome",
  name: "name",
  vehicle: "vehicle",
  odometer: "odometer",
  notify: "notify",
  drive: "drive",
  service: "service",
  cost: "cost",
  tracking: "tracking",
  worry: "worry",
  source: "source",
  analyzing: "analyzing",
  schedule: "compare",
  symptoms: "compare",
  compare: "compare",
  help: "reviews",
  reviews: "reviews",
  paywall: "paywall",
  offer: "offer",
  ready: "analyzing",
  reminders: "notify",
  plan: "notify",
  intro: "vehicle",
  free: "offer",
  features: "paywall",
  results: "compare",
  outlook: "compare",
  "a-screen-that-never-existed": "welcome",
};

test.each(Object.entries(RESUMED_BEFORE_DELETION))(
  "a persisted %s step resumes where it did before the deletion",
  (step, expected) => {
    expect(resumeRoute(step)).toBe(expected);
  }
);

test("the visible flow is the one the hidden screens were skipped out of", () => {
  // Next and Back, as they were with schedule/symptoms/help hidden.
  expect(nextRoute("analyzing")).toBe("compare");
  expect(nextRoute("compare")).toBe("reviews");
  expect(previousRoute("compare")).toBe("source");
  expect(previousRoute("reviews")).toBe("compare");
});
