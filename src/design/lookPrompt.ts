import { deleteState, getState, setState } from "../db/state";
import type { Theme } from "./theme";

/**
 * The one-time "pick your look" screen, after `app_design` ended (2026-11-26).
 *
 * Classic is the default for new installs, so the people with something to
 * choose are the ones already on Mascot (assigned arm A, or switched to it)
 * and subscribers, who paid for the app in whichever look they had. A free
 * install on Classic is never asked: nothing changed for it. Someone who
 * already picked a look in Settings has chosen, and isn't asked again.
 *
 * A store that couldn't answer (`pro: null`) asks Mascot installs anyway, since
 * they qualify either way, and leaves Classic ones for a launch where it
 * answers. Walled installs never get this far: `launchRoute` sends them to the
 * offer first, so they're asked on their first launch as a subscriber.
 */
export function shouldAskLook(input: {
  asked: boolean;
  override: Theme | null;
  pro: boolean | null;
  mascot: boolean;
}): boolean {
  if (input.asked || input.override !== null) return false;
  return input.pro === true || input.mascot;
}

const ASKED_KEY = "design.look_asked";

export function isLookAsked(): boolean {
  return getState(ASKED_KEY) !== null;
}

const SWITCHED_KEY = "design.look_switched";

/**
 * Set just before the look screen reloads the app into the other look. The
 * reload is a new launch to the code but not to the user, so the launch it
 * starts takes this and skips What's new and the win-back: no prompt piled on
 * the choice they just made. Read once.
 */
export function markLookSwitched(): void {
  setState(SWITCHED_KEY, new Date().toISOString());
}

export function consumeLookSwitched(): boolean {
  if (getState(SWITCHED_KEY) === null) return false;
  deleteState(SWITCHED_KEY);
  return true;
}

/** Stamped when the screen appears, like What's new: a force-quit has still
 *  been asked, and the screen never comes back. Settings keeps the switch. */
export function markLookAsked(): void {
  setState(ASKED_KEY, new Date().toISOString());
}
