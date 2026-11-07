import { act } from "react";
import { Animated, StyleSheet, Text } from "react-native";
import TestRenderer from "react-test-renderer";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let mockReduced = false;
jest.mock("../src/design/useReduceMotion", () => ({ useReduceMotion: () => mockReduced }));
jest.mock("../src/design/theme", () => ({ isRedesign: () => true }));
jest.mock("../src/units", () => ({ ...jest.requireActual("../src/units"), getDistanceUnit: () => "mi" }));
jest.mock("react-native-safe-area-context", () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }) }));

import { HeroCard } from "../src/redesign/HeroCard";
import { LoggedMoment } from "../src/redesign/LoggedMoment";
import { Road } from "../src/redesign/Road";
import { setLanguage } from "../src/i18n";

beforeAll(() => setLanguage("en"));

/** [r, g, b, a] from "#RRGGBB" or "rgba(r, g, b, a)", channels 0–255. */
function rgba(colour: string): [number, number, number, number] {
  if (colour.startsWith("#")) {
    return [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16)).concat(1) as never;
  }
  const [r, g, b, a = 1] = colour.match(/[\d.]+/g)!.map(Number);
  return [r, g, b, a];
}

/** WCAG relative luminance of an opaque colour. */
function luminance([r, g, b]: number[]): number {
  const [R, G, B] = [r, g, b].map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * R + 0.7152 * G + 0.0722 * B;
}

/** Contrast of the text reading `printed` against the nearest fill behind it,
 *  with translucent ink blended over that fill the way the screen draws it. */
function contrastOf(tree: TestRenderer.ReactTestRenderer, printed: string): number {
  let node: TestRenderer.ReactTestInstance | null = tree.root
    .findAllByType(Text)
    .find((n) => String(n.props.children).includes(printed))!;
  const ink = rgba(StyleSheet.flatten(node.props.style).color);
  let fill: string | undefined;
  while (node && !fill) {
    node = node.parent;
    fill = node && StyleSheet.flatten(node.props.style)?.backgroundColor;
  }
  const back = rgba(fill!);
  const seen = ink.slice(0, 3).map((c, i) => c * ink[3] + back[i] * (1 - ink[3]));
  const [hi, lo] = [luminance(seen), luminance(back)].sort((a, b) => b - a);
  return (hi + 0.05) / (lo + 0.05);
}

/** WCAG AA for text under 18pt. */
const SMALL_TEXT = 4.5;

function mount(el: React.ReactElement) {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(el);
  });
  return tree;
}

test("an on-schedule hero label is dark enough for small text", () => {
  const tree = mount(
    <HeroCard showCar={false} fig={{ kind: "date", vehicleId: "a", vehicleName: "A", type: "Oil Change", status: "ok", dueAt: "2027-03-01T00:00:00.000Z" }} />,
  );
  expect(contrastOf(tree, "Next up")).toBeGreaterThanOrEqual(SMALL_TEXT);
});

test("the logged moment's next line is readable on its card", () => {
  const tree = mount(<LoggedMoment visible service="Oil Change" next={{ dueOdometer: 53000 }} onDone={() => {}} />);
  expect(contrastOf(tree, "Next at")).toBeGreaterThanOrEqual(SMALL_TEXT);
});

test("road signs settle at once when Reduce Motion turns on after mount", () => {
  mockReduced = false;
  const road = { vehicleId: "a", vehicleName: "A", odometer: 1000, behind: [], ahead: [{ type: "Oil Change", status: "ok" as const, dueAt: "2027-03-01T00:00:00.000Z", last: { performed_at: "2026-09-01T00:00:00.000Z" } }] };
  const tree = mount(<Road road={road} mood="happy" showName={false} />);
  // The rise runs on the native driver, so the renderer's props never see the
  // value change; watch the value instead.
  const set = jest.spyOn(Animated.Value.prototype, "setValue");
  const stop = jest.spyOn(Animated.Value.prototype, "stopAnimation");
  mockReduced = true;
  act(() => tree.update(<Road road={road} mood="happy" showName={false} />));
  expect(stop).toHaveBeenCalled();
  expect(set).toHaveBeenCalledWith(1);
  set.mockRestore();
  stop.mockRestore();
});
