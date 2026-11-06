import { getState, setState } from "../db/state";
import type { CarPicture } from "./match";

/**
 * The paint an owner picked for their car's picture, kept per vehicle in the
 * app's state table (no migration). Stored by name and hex so a paint list that
 * changes later can still find it, or fall back without losing the colour.
 */
export type SavedLook = { paint: string; hex: string };

/** Colours offered for a body-type picture, where no factory list exists:
 *  graphite first (the default), then the common US colours, light to dark. */
export const BODY_SWATCHES = ["#3A3D42", "#F2F2EF", "#B9BCC0", "#7C8086", "#16181B", "#9E1B22", "#1F3F78", "#2F5640", "#8A6A48"];

/** Graphite: the body-type picture's colour until the owner picks one. */
export const DEFAULT_HEX = BODY_SWATCHES[0];

const key = (vehicleId: string) => `carlook.${vehicleId}`;

export function savedLook(vehicleId: string): SavedLook | null {
  try {
    const raw = getState(key(vehicleId));
    if (!raw) return null;
    const v = JSON.parse(raw) as Partial<SavedLook>;
    return typeof v.paint === "string" && typeof v.hex === "string" ? { paint: v.paint, hex: v.hex } : null;
  } catch {
    return null;
  }
}

export function saveLook(vehicleId: string, look: SavedLook): void {
  setState(key(vehicleId), JSON.stringify(look));
}

/** The colour to draw: the saved paint when it still belongs to this picture,
 *  else the model's first factory paint, else the saved colour, else graphite. */
export function paintFor(picture: CarPicture, saved: SavedLook | null): SavedLook {
  if (picture.kind === "model") {
    const hit = saved && picture.paints.find(([name]) => name === saved.paint);
    if (hit) return { paint: hit[0], hex: hit[1] };
    if (!saved) return { paint: picture.paints[0][0], hex: picture.paints[0][1] };
  }
  return saved ?? { paint: "", hex: DEFAULT_HEX };
}
