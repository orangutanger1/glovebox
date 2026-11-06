import { Image } from "react-native";
import { tokens } from "./tokens";

/**
 * Line icons, drawn in one grammar (24-unit grid, 1.8 stroke,
 * round caps) and shipped as white PNGs that are tinted here. PNGs rather than
 * a symbol library so arm A stays an OTA update; sources and the renderer are
 * in design-source/icons/.
 */
const ICONS = {
  today: require("../../assets/icons/today.png"),
  garage: require("../../assets/icons/garage.png"),
  settings: require("../../assets/icons/settings.png"),
  chevron: require("../../assets/icons/chevron.png"),
  back: require("../../assets/icons/back.png"),
  check: require("../../assets/icons/check.png"),
  bell: require("../../assets/icons/bell.png"),
  calendar: require("../../assets/icons/calendar.png"),
  gauge: require("../../assets/icons/gauge.png"),
  receipt: require("../../assets/icons/receipt.png"),
} as const;

export type IconName = keyof typeof ICONS;

export function Icon({
  name,
  size = 22,
  color = tokens.color.text,
}: {
  name: IconName;
  size?: number;
  color?: string;
}) {
  return (
    <Image
      source={ICONS[name]}
      style={{ width: size, height: size, tintColor: color }}
      accessibilityElementsHidden
      importantForAccessibility="no"
    />
  );
}
