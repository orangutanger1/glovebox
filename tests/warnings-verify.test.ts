import { alternatives, answerColour, litIn, pickForColour } from "../src/warnings/verify";

test("litIn follows the catalog's colours; other = green, blue or white", () => {
  expect(litIn("charging", "red")).toBe(true);
  expect(litIn("charging", "amber")).toBe(false);
  expect(litIn("check_engine", "amber")).toBe(true);
  expect(litIn("high_beam", "other")).toBe(true);
  expect(litIn("airbag", "amber")).toBe(true);
  expect(litIn("door_open", "amber")).toBe(true);
  expect(litIn("door_open", "other")).toBe(true);
  expect(litIn("nope", "red")).toBe(false);
});

test("pickForColour keeps the best candidate lit in that colour, above the floor", () => {
  const cands = [{ symbol: "charging", score: 0.6 }, { symbol: "check_engine", score: 0.4 }, { symbol: "low_fuel", score: 0.1 }];
  expect(pickForColour(cands, "red")).toBe("charging");
  expect(pickForColour(cands, "amber")).toBe("check_engine");
  // low_fuel is under 25% of the best: never switched to
  expect(pickForColour([{ symbol: "charging", score: 0.6 }, { symbol: "low_fuel", score: 0.1 }], "amber")).toBeNull();
});

test("alternatives: close to the best, not the current one, lit in the answered colour", () => {
  const cands = [{ symbol: "brake_system", score: 0.6 }, { symbol: "tpms", score: 0.5 }, { symbol: "abs", score: 0.2 }];
  expect(alternatives(cands, "brake_system")).toEqual(["tpms"]);
  expect(alternatives(cands, "tpms")).toEqual(["brake_system"]);
  expect(alternatives(cands, "brake_system", "other")).toEqual([]);
});

test("only red and amber are stored as a severity answer", () => {
  expect(answerColour("red")).toBe("red");
  expect(answerColour("amber")).toBe("amber");
  expect(answerColour("other")).toBeUndefined();
});
