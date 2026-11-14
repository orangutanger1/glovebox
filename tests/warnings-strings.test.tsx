import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { texts } from "./screen";
import { en } from "../src/i18n/catalog/en";
import { CATALOGS } from "../src/i18n/catalog";
import { SYMBOLS } from "../src/warnings/catalog";
import { ATTRIBUTIONS } from "../src/warnings/attributions";
import { setLanguage } from "../src/i18n";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
jest.mock("expo-router", () => ({ useRouter: () => ({ push: jest.fn(), back: jest.fn() }), Stack: { Screen: () => null } }));

import Credits from "../app/credits";

beforeAll(() => setLanguage("en"));

const value = (e: unknown) => (typeof e === "string" ? [e] : Object.values(e as object)) as string[];

test("every symbol has a name, a meaning and an action (or the stop/soon pair)", () => {
  for (const s of SYMBOLS) {
    const k = `warnings.symbol.${s.id}`;
    expect({ id: s.id, name: !!en[`${k}.name`], meaning: !!en[`${k}.meaning`] }).toEqual({ id: s.id, name: true, meaning: true });
    const single = !!en[`${k}.action`];
    const pair = !!en[`${k}.action.stop`] && !!en[`${k}.action.soon`];
    expect({ id: s.id, action: single || pair }).toEqual({ id: s.id, action: true });
  }
});

test("no warning copy says it is safe to drive or that you're fine", () => {
  for (const [key, entry] of Object.entries(en)) {
    if (!key.startsWith("warnings.")) continue;
    for (const v of value(entry)) expect({ key, v }).not.toEqual({ key, v: expect.stringMatching(/safe to drive|you're fine|you are fine/i) });
  }
});

test("every full catalog carries every warnings key", () => {
  const keys = Object.keys(en).filter((k) => k.startsWith("warnings.")).sort();
  for (const lang of ["de", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt-BR", "sv"]) {
    const cat = CATALOGS[lang as keyof typeof CATALOGS];
    expect({ lang, keys: Object.keys(cat).filter((k) => k.startsWith("warnings.")).sort() }).toEqual({ lang, keys });
  }
});

test("credits list every CC BY source, and the credits screen shows each", () => {
  const credits = ATTRIBUTIONS.map((a) => a.credit);
  expect(credits).toEqual(expect.arrayContaining([expect.stringContaining("project AutoCare"), expect.stringContaining("project Tell-Tale Detection - 2")]));
  for (const a of ATTRIBUTIONS) expect(a.licence).toMatch(/^CC BY(-SA)? \d\.\d$/);
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(createElement(Credits) as ReactElement);
  });
  const shown = texts(tree).join("\n");
  for (const a of ATTRIBUTIONS) expect(shown).toContain(a.credit);
});
