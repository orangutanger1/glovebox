import { View, type ViewStyle, type StyleProp } from "react-native";
import { BlurView } from "expo-blur";
import { tokens, withAlpha } from "./tokens";
import { isRedesign } from "./theme";

/** Arm A's pinned white sheet: rounded top corners lifted off the grey page
 *  (`top`), or a plain lifted band (`bottom`). */
export function sheetStyle(edge: "top" | "bottom"): ViewStyle {
  const sheet = edge === "top";
  return {
    backgroundColor: tokens.color.surface,
    borderTopLeftRadius: sheet ? 28 : 0,
    borderTopRightRadius: sheet ? 28 : 0,
    ...tokens.redesign.sheetShadow,
    shadowOffset: { width: 0, height: sheet ? -6 : 6 },
  };
}

/**
 * A blurred pane floating over the content beneath it. Used for sticky footers and headers
 * so content passes underneath instead of ending at a hard line.
 *
 * Blur is the most expensive thing in this system. One pane per screen, at a
 * screen edge, never inside a scrolling list — forty blurred rows will drop
 * frames on an iPhone 11.
 */
export function Glass({
  children,
  edge = "top",
  style,
}: {
  children: React.ReactNode;
  /** Which side faces the content, and therefore carries the hairline. */
  edge?: "top" | "bottom";
  style?: StyleProp<ViewStyle>;
}) {
  if (isRedesign()) {
    // Arm A of `app_design`: a pinned footer is the white sheet the onboarding
    // plan sheet is. No blur: on a light page a frosted pane reads as a
    // rendering fault.
    return (
      <View style={[sheetStyle(edge), style]}>
        <View style={{ paddingTop: edge === "top" ? tokens.space.sm : 0 }}>{children}</View>
      </View>
    );
  }
  return (
    <BlurView intensity={40} tint="dark" style={[{ overflow: "hidden" }, style]}>
      <View
        style={{
          borderTopWidth: edge === "top" ? 1 : 0,
          borderBottomWidth: edge === "bottom" ? 1 : 0,
          borderColor: tokens.color.hairline,
          backgroundColor: withAlpha(tokens.color.housing, 0.6),
        }}
      >
        {children}
      </View>
    </BlurView>
  );
}
