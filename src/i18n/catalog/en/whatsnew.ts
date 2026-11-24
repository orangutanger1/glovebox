import type { Fragment } from "../types";

/**
 * "What's new" after a major release, and the rate screen that follows it.
 *
 * The items are keyed by `Release.items` in `src/whatsnew/state.ts`; a new
 * release adds its own `whatsnew.<item>.*` pair here. The rate screen asks
 * once, plainly, and never hints at the stars it wants.
 */
export const whatsnew: Fragment = {
  "whatsnew.title": "What's new",
  "whatsnew.subtitle": "Since you set up Wrenchy:",
  "whatsnew.reminders.title": "Reminders a week ahead",
  "whatsnew.reminders.body":
    "You hear about a service 7 days before it's due, with time to book it. If it slips past, one reminder a month, three at most.",
  "whatsnew.cards.title": "Tap any service",
  "whatsnew.cards.body": "Each opens a short card: what it is, why it matters, and whether you can do it yourself.",
  "whatsnew.widget.title": "Next service on your Home Screen",
  "whatsnew.widget.body": "Add the Wrenchy widget to see what's due without opening the app.",
  "whatsnew.warnings.title": "Read a dashboard warning light",
  "whatsnew.warnings.body": "Open your car and photograph a lit light to see what it means and how soon to get it checked. Knows 40 symbols, from check engine to ABS. The photo is read on your iPhone and stays there.",
  "whatsnew.warningsTodo.title": "Keep track of a light",
  "whatsnew.warningsTodo.body": "Add it to your car's To-do, or get a reminder to have it checked.",
  "whatsnew.cta": "Continue",

  "whatsnew.rate.title": "Enjoying Wrenchy?",
  "whatsnew.rate.body": "A rating is how other drivers find Wrenchy. It takes a few seconds.",
  "whatsnew.rate.proof": { one: "{rating} ★ from {count} rating", other: "{rating} ★ from {count} ratings" },
  "whatsnew.rate.cta": "Rate Wrenchy",
  "whatsnew.rate.thanks": "Thank you. If you'd like to say more, a written review helps other drivers most.",
  "whatsnew.rate.write": "Write a review",
  "whatsnew.rate.feedback": "Send feedback",
  "whatsnew.rate.close": "Not now",
  "whatsnew.rate.done": "Done",
};
