import { readFileSync } from "node:fs";
import { join } from "node:path";
import { carPicture, fold, pickCar } from "../src/carlook/match";

// The same messy inputs the reference matcher (design-source/classic-plus/v2/real/lookup/match.py)
// passes; the two must agree. [make, model, year, name, expected id or null]
type Case = [string, string, number | null, string, string | null];
const CASES: Case[] = JSON.parse(readFileSync(join(__dirname, "fixtures-carlook-cases.json"), "utf8"));

describe("pickCar", () => {
  it("has the reference cases", () => {
    expect(CASES.length).toBeGreaterThanOrEqual(115);
  });

  it.each(CASES)("%s / %s / %s / %s → %s", (make, model, year, name, want) => {
    expect(pickCar(make, model, year ?? undefined, name).id).toBe(want);
  });
});

describe("fold", () => {
  it("splits letters from digits and drops punctuation and accents", () => {
    expect(fold("CX-5")).toBe("cx 5");
    expect(fold("Silverado 2500HD")).toBe("silverado 2500 hd");
    expect(fold("Škoda")).toBe("skoda");
  });
});

describe("carPicture", () => {
  it("gives the real model with its paints when it matches", () => {
    const p = carPicture({ make: "Honda", model: "Civic EX", year: 2018 });
    expect(p).toMatchObject({ kind: "model", id: "civic-g10" });
    expect(p && p.kind === "model" && p.paints.length).toBeGreaterThan(5);
  });

  it("falls back to the body type the owner chose", () => {
    expect(carPicture({ make: "Volvo", model: "XC90", year: 2019, body_style: "suv" })).toMatchObject({ kind: "body", id: "suv" });
  });

  it("gives nothing without a match or a body type", () => {
    expect(carPicture({ make: "Volvo", model: "XC90", year: 2019 })).toBeNull();
  });
});
