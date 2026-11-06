/** The seven bodies, ordered roughly by prevalence so the common answer is the
 *  first thumb reach. No screen asks for one yet: Classic+ (in reserve, see
 *  docs/DECISIONS.md) uses them as the picture for models it has no art for. */
export const BODY_STYLES = [
  "sedan",
  "hatchback",
  "coupe",
  "wagon",
  "suv",
  "pickup",
  "van",
] as const;

export type BodyStyle = (typeof BODY_STYLES)[number];

export function isBodyStyle(value: string): value is BodyStyle {
  return (BODY_STYLES as readonly string[]).includes(value);
}
