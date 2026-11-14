import { dueAtFor, needsTodo, severityFor, sortByUrgency, symbolDef } from "../src/warnings";

describe("severityFor", () => {
  it.each([
    ["yes", "stop"],
    ["unsure", "stop"],
    ["no", "soon"],
    [undefined, "stop"],
  ] as const)("check engine, flashing %s -> %s", (flashing, sev) => {
    expect(severityFor("check_engine", { flashing })).toBe(sev);
  });
  it("brake system follows the lit colour; unanswered is the more urgent", () => {
    expect(severityFor("brake_system", { colour: "red" })).toBe("stop");
    expect(severityFor("brake_system", { colour: "amber" })).toBe("soon");
    expect(severityFor("brake_system", {})).toBe("stop");
  });
  it("other symbols keep the catalog severity", () => {
    expect(severityFor("oil_pressure", {})).toBe("stop");
    expect(severityFor("seat_belt", {})).toBe("info");
    expect(severityFor("low_fuel", {})).toBe("soon");
  });
});

describe("needsTodo", () => {
  it("low fuel is soon but never a To-do", () => {
    expect(needsTodo("low_fuel", "soon")).toBe(false);
  });
  it("info never, stop symbols yes", () => {
    expect(needsTodo("seat_belt", "info")).toBe(false);
    expect(needsTodo("oil_pressure", "stop")).toBe(true);
    expect(needsTodo("brake_system", "info")).toBe(false);
  });
  it("unknown symbol is not a To-do", () => {
    expect(symbolDef("nope")).toBeUndefined();
    expect(needsTodo("nope", "stop")).toBe(false);
  });
});

describe("dueAtFor", () => {
  const found = new Date(2026, 10, 10, 15, 0);
  it("stop: end of the found day, local", () => {
    expect(dueAtFor("stop", found)).toBe(new Date(2026, 10, 10, 23, 59).toISOString());
  });
  it("soon: +7 days at 09:00 local", () => {
    expect(dueAtFor("soon", found)).toBe(new Date(2026, 10, 17, 9, 0).toISOString());
  });
  it("info: none", () => {
    expect(dueAtFor("info", found)).toBeUndefined();
  });
});

it("sortByUrgency is stop, soon, info and stable", () => {
  const items = [
    { k: "a", severity: "info" as const },
    { k: "b", severity: "soon" as const },
    { k: "c", severity: "stop" as const },
    { k: "d", severity: "soon" as const },
    { k: "e", severity: "stop" as const },
  ];
  expect(sortByUrgency(items).map((i) => i.k)).toEqual(["c", "e", "b", "d", "a"]);
  expect(items.map((i) => i.k)).toEqual(["a", "b", "c", "d", "e"]);
});
