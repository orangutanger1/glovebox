// Severity, To-do and due-date rules for the warning-light reader (spec: docs/superpowers/specs/
// 2026-11-10-warning-light-reader-design.md). Pure: the catalog says what a symbol is, the user's answers settle
// the two cases a photo cannot (a flashing check engine light, a symbol whose colour decides).

import { SYMBOLS, type LitColour, type Severity, type SymbolDef } from "./catalog";

export type { LitColour, Severity, SymbolDef } from "./catalog";

const BY_ID = new Map(SYMBOLS.map((s) => [s.id, s]));

export function symbolDef(id: string): SymbolDef | undefined {
  return BY_ID.get(id);
}

export type Answers = { flashing?: "yes" | "no" | "unsure"; colour?: LitColour };

const RANK: Record<Severity, number> = { stop: 0, soon: 1, info: 2 };

export function severityFor(id: string, answers: Answers): Severity {
  const def = symbolDef(id);
  if (!def) return "info";
  if (def.flashingQuestion) return answers.flashing === "no" ? "soon" : "stop";
  if (def.colourDecides) {
    if (answers.colour === "red") return "stop";
    if (answers.colour === "amber") return "soon";
    // unanswered (or a colour this symbol is never lit in): the more urgent of red and amber
    return def.colours.includes("red") ? "stop" : "soon";
  }
  return def.severity;
}

export function needsTodo(id: string, severity: Severity): boolean {
  return severity !== "info" && (symbolDef(id)?.todo ?? false);
}

/** stop: end of the local day it was found (23:59); soon: 7 days on at 09:00 local; info: none. ISO instants. */
export function dueAtFor(severity: Severity, foundAt: Date): string | undefined {
  const y = foundAt.getFullYear();
  const m = foundAt.getMonth();
  const d = foundAt.getDate();
  if (severity === "stop") return new Date(y, m, d, 23, 59).toISOString();
  if (severity === "soon") return new Date(y, m, d + 7, 9, 0).toISOString();
  return undefined;
}

export function sortByUrgency<T extends { severity: Severity }>(items: T[]): T[] {
  return [...items].sort((a, b) => RANK[a.severity] - RANK[b.severity]);
}

export function moreUrgent(a: Severity, b: Severity): Severity {
  return RANK[a] <= RANK[b] ? a : b;
}
