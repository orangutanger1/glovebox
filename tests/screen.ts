import { act, type ReactTestInstance, type ReactTestRenderer } from "react-test-renderer";

/**
 * Reading and pressing a rendered screen the way a user meets it: by the text
 * on the glass. Finding a control by its component's function name instead
 * breaks on a rename or a wrapper that changes nothing anyone can see.
 */

type Root = ReactTestRenderer | ReactTestInstance;
const rootOf = (r: Root): ReactTestInstance => ("root" in r ? r.root : r);

function ownText(node: ReactTestInstance): string {
  return node.children.filter((c): c is string => typeof c === "string").join("");
}

/** Every piece of text the screen prints, in render order. */
export function texts(r: Root): string[] {
  return rootOf(r)
    .findAll((n) => typeof n.type === "string")
    .map(ownText)
    .filter((s) => s.length > 0);
}

/** The innermost pressable whose printed text includes `label`. */
export function pressable(r: Root, label: string): ReactTestInstance {
  const hits = rootOf(r).findAll(
    (n) => typeof n.props.onPress === "function" && texts(n).some((s) => s.includes(label))
  );
  if (hits.length === 0) throw new Error(`nothing pressable reads "${label}"`);
  return hits[hits.length - 1];
}

/** Presses the control reading `label` and lets what it starts settle. */
export async function press(r: Root, label: string): Promise<void> {
  const target = pressable(r, label);
  await act(async () => {
    await target.props.onPress();
  });
}
