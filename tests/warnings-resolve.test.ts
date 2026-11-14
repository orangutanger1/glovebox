import { resolvePrompt, warningsResolvedBy } from "../src/warnings/resolve";
import { setLanguage } from "../src/i18n";
import type { WarningLight } from "../src/db/warnings";

beforeAll(() => setLanguage("en"));

const w = (symbol: string): WarningLight =>
  ({ id: symbol, vehicle_id: "v1", symbol, severity: "stop", remind: 1, found_at: "", created_at: "" }) as WarningLight;

test("the question names every light that Yes would resolve", () => {
  const matches = warningsResolvedBy("Brake Inspection", [w("brake_system"), w("abs"), w("tpms")]);
  expect(matches.map((m) => m.symbol)).toEqual(["brake_system", "abs"]);
  const q = resolvePrompt(matches);
  expect(q).toContain("Brake system");
  expect(q).toContain("ABS");
  expect(q).not.toContain("Tire");
});

test("one light reads as before", () => {
  expect(resolvePrompt([w("oil_pressure")])).toBe("Is the Oil pressure light fixed too?");
});
