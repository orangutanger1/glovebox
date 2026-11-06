import { act } from "react";
import { Image } from "react-native";
import TestRenderer from "react-test-renderer";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("../src/design/theme", () => ({ isRedesign: () => true }));

import { Mascot } from "../src/mascot/Mascot";

function sourceOf(animate: boolean) {
  let tree!: TestRenderer.ReactTestRenderer;
  act(() => {
    tree = TestRenderer.create(<Mascot mood="happy" size={100} animate={animate} />);
  });
  const src = tree.root.findByType(Image).props.source;
  act(() => tree.unmount());
  return src;
}

test("the loop is the one graded to arm A's warm page", () => {
  expect(sourceOf(true)).toBe(require("../assets/mascot/v2/car-happy.gif"));
});

test("without animate it is the still", () => {
  expect(sourceOf(false)).toBe(require("../assets/mascot/car-happy.png"));
});
