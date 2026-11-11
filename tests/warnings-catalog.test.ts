import { SYMBOLS } from "../src/warnings/catalog";

test("the catalog covers the lights most cars share, about forty of them", () => {
  expect(SYMBOLS.length).toBeGreaterThanOrEqual(35);
  expect(SYMBOLS.length).toBeLessThanOrEqual(45);
});

test("every id is a plain snake_case key, safe for i18n keys and analytics", () => {
  for (const s of SYMBOLS) expect(s.id).toMatch(/^[a-z0-9_]+$/);
});
