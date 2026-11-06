import { getState } from "../db/state";

/**
 * What the two survey questions (src/survey) have stored. Read on every
 * analytics event, so nothing here imports analytics or may throw.
 */

export const SOURCES = ["tiktok", "instagram", "youtube", "app_store", "friend", "other"] as const;
export type Source = (typeof SOURCES)[number];

export const OBJECTIONS = ["price", "try_first", "browsing", "no_car", "other"] as const;
export type Objection = (typeof OBJECTIONS)[number];

/** Where the objection was asked: the decline button, or backing out of
 *  Apple's payment sheet after tapping buy. */
export type ObjectionTrigger = "declined" | "sheet_cancelled";

export const SOURCE_KEY = "survey.source";
export const OBJECTION_KEY = "survey.objection";

/** The stored answer, or null when the question was never answered or holds
 *  a value this build does not know. Never throws. */
export function getSource(): Source | null {
  try {
    const raw = getState(SOURCE_KEY);
    return raw !== null && (SOURCES as readonly string[]).includes(raw) ? (raw as Source) : null;
  } catch {
    return null;
  }
}

/** `heard_from` for every event, "unanswered" until the question has been.
 *  Read by analytics on every event, so it must never throw. */
export function sourceProperties(): Record<string, string> {
  return { heard_from: getSource() ?? "unanswered" };
}

/** Whether this install has not yet been asked what stopped it. Asked once,
 *  whichever trigger reaches it first. */
export function shouldAskObjection(): boolean {
  try {
    return getState(OBJECTION_KEY) === null;
  } catch {
    return false;
  }
}
