import { createElement, type ReactElement } from "react";
import { act } from "react";
import TestRenderer from "react-test-renderer";
import { Text } from "react-native";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("../src/db/client", () => {
  const Sqlite = require("better-sqlite3");
  const db = new Sqlite(":memory:");
  const { applyMigrations } = jest.requireActual("../src/db/schema");
  applyMigrations((sql: string) => db.exec(sql), 0);
  return {
    getDb: () => ({
      runSync: (sql: string, p: unknown[] = []) => db.prepare(sql).run(...p),
      getFirstSync: (sql: string, p: unknown[] = []) => db.prepare(sql).get(...p) ?? null,
      getAllSync: (sql: string, p: unknown[] = []) => db.prepare(sql).all(...p),
    }),
  };
});
jest.mock("react-native-safe-area-context", () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }) }));

import { LoggedMoment } from "../src/redesign/LoggedMoment";
import { Mascot } from "../src/mascot/Mascot";
import { getDb } from "../src/db/client";
import { setState } from "../src/db/state";
import { resetDesignCache } from "../src/design/theme";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));
beforeEach(() => {
  getDb().runSync("DELETE FROM app_state", []);
  resetDesignCache();
});

function render() {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(
      createElement(LoggedMoment, { visible: true, service: "Oil Change", next: null, onDone: () => {} }) as ReactElement,
    );
  });
  return tree;
}
const texts = (tree: TestRenderer.ReactTestRenderer) =>
  tree.root.findAllByType(Text).map((n) => [n.props.children].flat().join(""));

test("Classic gets the full-screen moment without the mascot", () => {
  const tree = render();
  expect(texts(tree)).toContain("Oil Change logged.");
  expect(texts(tree)).toContain("Done");
  expect(tree.root.findAllByType(Mascot)).toHaveLength(0);
});

test("Mascot keeps the celebrating car", () => {
  setState("experiment.app_design", "redesign");
  const tree = render();
  expect(tree.root.findAllByType(Mascot)).toHaveLength(1);
});
