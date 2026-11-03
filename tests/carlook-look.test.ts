const state = new Map<string, string>();
jest.mock("../src/db/state", () => ({
  getState: (k: string) => state.get(k) ?? null,
  setState: (k: string, v: string) => void state.set(k, v),
}));
const downloads: string[] = [];
jest.mock("expo-file-system", () => {
  class Entry {
    uri: string;
    constructor(...parts: unknown[]) {
      this.uri = parts.map((p) => (typeof p === "string" ? p : (p as Entry).uri)).join("/");
    }
    exists = false;
    size = 0;
    create() {}
    delete() {}
  }
  class File extends Entry {
    static downloadFileAsync = async (url: string) => {
      downloads.push(url);
      throw new Error("offline");
    };
  }
  return { Directory: Entry, File, Paths: { document: "doc" } };
});

import { DEFAULT_HEX, paintFor, saveLook, savedLook } from "../src/carlook/look";
import { carPicture } from "../src/carlook/match";
import { CAR_PICTURES } from "../src/carlook/flag";
import { carLayers } from "../src/carlook/files";

const civic = carPicture({ make: "Honda", model: "Civic", year: 2018 })!;
const suv = carPicture({ make: "Volvo", model: "XC90", year: 2019, body_style: "suv" })!;

describe("paintFor", () => {
  it("starts a real model in its first factory paint", () => {
    expect(civic.kind).toBe("model");
    if (civic.kind !== "model") return;
    expect(paintFor(civic, null)).toEqual({ paint: civic.paints[0][0], hex: civic.paints[0][1] });
  });

  it("keeps a saved paint the model was sold in, at the catalog's hex", () => {
    if (civic.kind !== "model") return;
    const [name, hex] = civic.paints[2];
    expect(paintFor(civic, { paint: name, hex: "#000000" })).toEqual({ paint: name, hex });
  });

  it("keeps the saved colour when the paint is not in this model's list", () => {
    expect(paintFor(civic, { paint: "Gone Blue", hex: "#123456" })).toEqual({ paint: "Gone Blue", hex: "#123456" });
  });

  it("draws a body type in graphite until a colour is picked", () => {
    expect(paintFor(suv, null)).toEqual({ paint: "", hex: DEFAULT_HEX });
  });
});

describe("while the flag is off", () => {
  it("is off", () => {
    expect(CAR_PICTURES).toBe(false);
  });

  it("downloads nothing", async () => {
    await expect(carLayers("civic-g10")).resolves.toBeNull();
    expect(downloads).toEqual([]);
  });
});

describe("savedLook", () => {
  it("round-trips per vehicle and ignores junk", () => {
    expect(savedLook("v1")).toBeNull();
    saveLook("v1", { paint: "Rallye Red", hex: "#B5121B" });
    expect(savedLook("v1")).toEqual({ paint: "Rallye Red", hex: "#B5121B" });
    expect(savedLook("v2")).toBeNull();
    state.set("carlook.v3", "{not json");
    expect(savedLook("v3")).toBeNull();
  });
});
