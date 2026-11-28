// The check a scanned light goes through before the app says what it means (2026-11-26). The detector reads the
// shape and can confuse look-alikes (an amber check-engine lamp scored as the red charging light); the user reads
// the colour, which a phone photo cannot be trusted with (sensors clip red to orange). So a scanned card shows the
// detector's best symbol next to the user's own photo, asks the lamp's colour, and keeps only symbols that are
// lit in that colour; the user can also switch to another candidate, or say it's none of them.

import { symbolDef, type LitColour } from "./index";

/** The colour chips on a scanned card. "other" = green, blue or white. */
export type SeenColour = "red" | "amber" | "other";
export const SEEN_COLOURS: SeenColour[] = ["red", "amber", "other"];

export type Cand = { symbol: string; score: number };

/** A candidate below this share of the lamp's best score is never offered or switched to. */
export const CAND_FLOOR = 0.25;
/** "Or is it…" offers candidates at or above this share of the best score. */
export const ALT_SHARE = 0.6;

const LIT: Record<SeenColour, LitColour[]> = { red: ["red"], amber: ["amber"], other: ["green", "blue", "white"] };

export function litIn(symbol: string, colour: SeenColour): boolean {
  const def = symbolDef(symbol);
  return !!def && def.colours.some((c) => LIT[colour].includes(c));
}

/** The candidates worth showing at all, best first. */
export function usable(cands: Cand[]): Cand[] {
  const top = cands[0]?.score ?? 0;
  return cands.filter((c) => c.score >= CAND_FLOOR * top);
}

/** The symbol a card should name once the user has said the colour: the best candidate lit in it, or null (no
 * symbol we know matches: the card sends the user to the list). */
export function pickForColour(cands: Cand[], colour: SeenColour): string | null {
  return usable(cands).find((c) => litIn(c.symbol, colour))?.symbol ?? null;
}

/** Other candidates to offer ("or is it one of these?"): close to the best, lit in the colour if one is known. */
export function alternatives(cands: Cand[], current: string, colour?: SeenColour): string[] {
  const top = cands[0]?.score ?? 0;
  return cands
    .filter((c) => c.symbol !== current && c.score >= ALT_SHARE * top && (!colour || litIn(c.symbol, colour)))
    .map((c) => c.symbol)
    .slice(0, 3);
}

/** The colour to store as the answer for severity: only red and amber decide a level. */
export function answerColour(colour: SeenColour): LitColour | undefined {
  return colour === "other" ? undefined : colour;
}
