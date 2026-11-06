/**
 * The onboarding route graph.
 *
 * The flow used to be six screens of setup: ask for the car, ask for the
 * mileage, ask for one service, show it back, ask for notifications, present
 * the paywall. It collected the data the app needs and then asked for money
 * having never once told the user what the money was for.
 *
 * The shape here is the conversion structure the product was modelled on:
 * quiz, then a computed result, then the gap the app closes, then evidence,
 * then the offer. Every screen after the quiz is built from the user's own
 * answers, so none of it is a feature tour.
 *
 * The tail is a ladder, and the order of it is the whole conversion argument.
 * "paywall" asks for money and offers no way past itself except the sheet.
 * "offer" catches the user who closed that sheet and gives them the trial,
 * which is worth more here than it is up front: a trial shown first is handed
 * to everyone who would have paid outright. A user who closes that one too has
 * declined twice, and the flow keeps them on it: there is nothing left to sell,
 * and both of the screens that used to follow — a free-tier landing and then a
 * wall repeating the same argument with the offer taken off it — were the app
 * spending its last screen on something other than the ask.
 *
 * One ordered array is the whole navigation model: Back is the entry before
 * you, Continue is the entry after you, and no screen hard-codes the name of
 * its neighbour. Inserting or removing a screen is a one-line edit to FLOW.
 */
export const FLOW = [
  "welcome",
  // Who the driver is, before anything is asked about the car. One field, and
  // the only thing the app ever learns about the person: it is read back on
  // both screens that ask for money and in every reminder the app sends.
  // Before the quiz because that is where an introduction goes — asked after
  // six questions it reads as a form field the app forgot, and asked after the
  // results it reads as a condition on seeing them.
  "name",
  // The quiz. Six questions, all of which change what the app computes.
  "vehicle",
  "odometer",
  // The notification ask, two questions in.
  //
  // It used to be the last screen before the paywall, which covered exactly one
  // drop-off — the one at the ask for money. Then it moved to just after the
  // computed result, which still left eleven screens in front of it. Both
  // versions had the same hole: everybody who quit inside the quiz quit with
  // notifications never requested, and an install the app cannot notify is an
  // install it cannot invite back. An abandoned flow has a half-written car in
  // it and no way to say so.
  //
  // Here is the earliest point at which the ask is still about something. The
  // car and its mileage are known, so the screen can name the vehicle it will
  // be sending reminders about; one question earlier there is no car at all,
  // and "allow notifications?" with nothing behind it is the context-free ask
  // opt-in collapses on. The full plan is not computed yet — the screen falls
  // back to the tracked schedule for this car, which is the honest version of
  // the same promise at this point in the flow.
  "notify",
  "drive",
  "service",
  // The one outside figure in the flow, placed on the answer it is about. The
  // user has just said when the car was last serviced, and 41% of cars being
  // behind on one is the sentence that follows. It used to sit beside
  // "compare" at the end of the story, which put the flow's two statistic
  // screens back to back: two figures in a row read as a slide deck, and the
  // second was skimmed. Splitting them gives each one a page to itself. The
  // screen carries nothing of the user's own, so it sits between two questions
  // without depending on either.
  "cost",
  "tracking",
  "worry",
  // Where the install came from. Not a quiz question — it changes nothing
  // the app computes, so it gets no counter — but the one answer the event
  // stream cannot infer: the install spikes come from TikTok slideshows and
  // arrive with no campaign attached. Last before the loader, where the user
  // has momentum and has already answered six questions; asked first, it
  // reads as a sign-up form.
  "source",
  // The payoff, in the order that earns the ask.
  "analyzing",
  // The second of the two outside-figure screens, and the counterpart to
  // "cost", which sits back inside the quiz.
  //
  // "cost" is how many cars are behind. This is the gap between the two ways
  // of spending on one: kept to schedule against caught late. It is a chart
  // rather than a paragraph because the whole claim is a comparison, and a
  // comparison drawn is read in one look and a comparison written is read
  // twice or not at all.
  "compare",
  "reviews",
  "paywall",
  "offer",
] as const;

export type OnboardingRoute = (typeof FLOW)[number];

/**
 * The screens that ask a question, in order. They get "QUESTION n / 6" and a
 * lamp row; the narrative screens after them deliberately get neither, because
 * a progress counter on a story tells the user how much of it they can skim.
 */
export const QUIZ: readonly OnboardingRoute[] = [
  "vehicle",
  "odometer",
  "drive",
  "service",
  "tracking",
  "worry",
];

export function isOnboardingRoute(value: string): value is OnboardingRoute {
  return (FLOW as readonly string[]).includes(value);
}

/**
 * Whether a step is in the ask: the paywall and everything after it. A user
 * parked here has answered every question and been shown the price, which
 * changes what the app may honestly say to bring them back — the resume
 * nudges switch copy on it. Read from the array so a screen added in front
 * of the paywall moves the line without anyone touching this.
 */
export function isAskStep(step: string | null): boolean {
  if (step === null) return false;
  const at = (FLOW as readonly string[]).indexOf(step);
  return at >= 0 && at >= FLOW.indexOf("paywall");
}
