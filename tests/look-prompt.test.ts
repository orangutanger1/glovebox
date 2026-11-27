// The same in-memory app_state the other logic tests use.
jest.mock("../src/db/client", () => {
  const Sqlite = require("better-sqlite3");
  const db = new Sqlite(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      runSync: (sql: string, params: unknown[] = []) => db.prepare(sql).run(...params),
      getFirstSync: (sql: string, params: unknown[] = []) =>
        db.prepare(sql).get(...params) ?? null,
      getAllSync: (sql: string, params: unknown[] = []) => db.prepare(sql).all(...params),
    }),
  };
});

import { consumeLookSwitched, isLookAsked, markLookAsked, markLookSwitched, shouldAskLook } from "../src/design/lookPrompt";
import { getDb } from "../src/db/client";

const base = { asked: false, override: null, pro: false, mascot: false } as const;
const ask = (over: Partial<Parameters<typeof shouldAskLook>[0]>) => shouldAskLook({ ...base, ...over });

beforeEach(() => getDb().runSync("DELETE FROM app_state", []));

describe("shouldAskLook", () => {
  test("a subscriber is asked, whichever look", () => {
    expect(ask({ pro: true })).toBe(true);
    expect(ask({ pro: true, mascot: true })).toBe(true);
  });
  test("a free install on Mascot is asked", () => {
    expect(ask({ mascot: true })).toBe(true);
  });
  test("a free install on Classic is never asked", () => {
    expect(ask({})).toBe(false);
  });
  test("no store answer: Mascot is asked, Classic waits", () => {
    expect(ask({ pro: null, mascot: true })).toBe(true);
    expect(ask({ pro: null })).toBe(false);
  });
  test("once asked, or once a look was picked in Settings, never again", () => {
    expect(ask({ pro: true, asked: true })).toBe(false);
    expect(ask({ pro: true, override: "classic" })).toBe(false);
    expect(ask({ mascot: true, override: "redesign" })).toBe(false);
  });
});

test("the asked mark persists", () => {
  expect(isLookAsked()).toBe(false);
  markLookAsked();
  expect(isLookAsked()).toBe(true);
});

test("a switch made on the look screen quiets exactly the next launch", () => {
  expect(consumeLookSwitched()).toBe(false);
  markLookSwitched();
  expect(consumeLookSwitched()).toBe(true);
  expect(consumeLookSwitched()).toBe(false);
});
