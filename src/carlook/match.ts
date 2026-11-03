/**
 * Which picture shows the owner's car: one of the 100 real model-generations in
 * the catalog, the body type they chose, or nothing.
 *
 * Make and model are free text, so this reads them the way people type them —
 * "chevy", "f150 xlt", "Toyota Camry" in the make field, or only a name like
 * "2017 Honda Civic" — and refuses near misses that would draw the wrong car
 * (F-250, CX-50, Rogue Sport, a hatchback of a sedan we drew). It runs on the
 * phone; only the chosen picture is ever requested.
 *
 * A port of design-source/classic-plus/v2/real/lookup/match.py. The two share
 * tests/fixtures-carlook-cases.json and must agree.
 */
import { BODY_ASPECT, CatalogModel, MAKES, MODELS } from "./catalog";

/** Lower case, accents and punctuation gone, letters split from digits:
 *  "CX-5" → "cx 5", "2500HD" → "2500 hd", so names match word for word. */
export function fold(s: string | null | undefined): string {
  const t = (s ?? "")
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/(?<=[a-z])(?=[0-9])|(?<=[0-9])(?=[a-z])/g, " ");
  return (t.match(/[a-z0-9]+/g) ?? []).join(" ");
}

const compact = (s: string) => s.replace(/ /g, "");
const MAKE_SPELLINGS = Object.keys(MAKES).sort((a, b) => b.length - a.length);

/** The longest make spelling at the start of the text, and what follows it. */
function findMake(text: string): [string | null, string] {
  const t = fold(text);
  for (const a of MAKE_SPELLINGS) {
    if (t === a || t.startsWith(a + " ")) return [MAKES[a], t.slice(a.length).trim()];
    if (compact(a).length >= 3 && compact(t) === compact(a)) return [MAKES[a], ""];
  }
  return [null, t];
}

export type Pick = { id: string | null; reason: string };

export function pickCar(make: string | null | undefined, model: string | null | undefined, year?: number | null, name = ""): Pick {
  const hasMake = fold(make).length > 0;
  let [mk, rest] = hasMake ? findMake(make as string) : [null, ""];
  if (hasMake && !mk) return { id: null, reason: "make not covered" };
  let m = fold(model);
  if (mk && rest) m = `${rest} ${m}`.trim(); // "Toyota Camry" typed into the make field
  let y = year ?? null;
  if (!mk) {
    // No make: try the vehicle's name ("2017 Honda Civic").
    const folded = fold(name);
    [mk, rest] = findMake(folded.replace(/^(19|20)\d\d\s+/, ""));
    if (!mk) return { id: null, reason: "no make" };
    m = m || rest;
    if (y === null) {
      const lead = folded.match(/^((19|20)\d\d)\s/);
      y = lead ? Number(lead[1]) : null;
    }
  }
  if (mk === "Dodge" && m.split(" ")[0] === "ram") {
    mk = "Ram"; // "Dodge Ram 1500"
    m = m.slice(3).trim() || "1500";
  }
  const words = m.split(" ").filter(Boolean);

  const hits: [CatalogModel, string][] = [];
  for (const c of MODELS) {
    if (c.make !== mk) continue;
    // The model must start with one of the names, word for word ("cx 5" matches "cx 5 touring", not "cx 50").
    const nameHit = c.names.find((n) => {
      const nw = n.split(" ");
      return nw.every((w, i) => words[i] === w);
    });
    if (!nameHit) continue;
    const tail = words.slice(nameHit.split(" ").length);
    const tailS = ` ${tail.join(" ")} `;
    if (c.not.some((n) => (n.includes(" ") ? tailS.includes(` ${n} `) : tail.includes(n)))) continue;
    hits.push([c, nameHit]);
  }
  if (hits.length === 0) return { id: null, reason: "model not covered" };
  // "grand cherokee" beats "cherokee".
  const best = Math.max(...hits.map(([, n]) => n.split(" ").length));
  const top = hits.filter(([, n]) => n.split(" ").length === best);
  // A word that names one generation, in the years it was sold beside the next ("Silverado 1500 LD", 2019).
  for (const [c] of top) {
    const g = c.genWords;
    if (g && y !== null && g.words.some((w) => words.includes(w)) && g.years.includes(y)) return { id: c.id, reason: "generation word" };
  }
  if (y === null) return top.length === 1 ? { id: top[0][0].id, reason: "only one generation" } : { id: null, reason: "needs year" };
  const inYears = top.find(([c]) => c.y0 <= (y as number) && (y as number) <= c.y1);
  return inYears ? { id: inYears[0].id, reason: "match" } : { id: null, reason: "year not covered" };
}

export type VehicleForPicture = {
  make?: string | null;
  model?: string | null;
  year?: number | null;
  name?: string | null;
  body_style?: string | null;
};

export type CarPicture =
  | { kind: "model"; id: string; aspect: number; paints: [name: string, hex: string][] }
  | { kind: "body"; id: string; aspect: number };

/** The picture to draw for a vehicle, or null when there is neither a model match nor a body type. */
export function carPicture(v: VehicleForPicture): CarPicture | null {
  const { id } = pickCar(v.make, v.model, v.year, v.name ?? "");
  const model = id ? MODELS.find((c) => c.id === id) : undefined;
  if (model) return { kind: "model", id: model.id, aspect: model.aspect, paints: model.paints };
  const body = v.body_style ?? "";
  return body in BODY_ASPECT ? { kind: "body", id: body, aspect: BODY_ASPECT[body] } : null;
}
