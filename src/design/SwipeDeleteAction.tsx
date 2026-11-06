import { Pressable, Text } from "react-native";
import { isRedesign } from "./theme";
import { tokens } from "./tokens";

/**
 * The red action behind a right-swipe: one gesture for "take this out of the
 * list", whichever list it is. Each list keeps the corner of the rows it sits
 * beside.
 */
export function SwipeDeleteAction({
  label,
  onPress,
  radius,
}: {
  label: string;
  onPress: () => void;
  radius: keyof typeof tokens.radius;
}) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      style={{
        justifyContent: "center",
        marginLeft: tokens.space.sm,
        paddingHorizontal: tokens.space.md,
        backgroundColor: tokens.color.red,
        borderRadius: tokens.radius[radius],
      }}
    >
      <Text
        style={{
          ...tokens.text.legend,
          color: isRedesign() ? tokens.color.onAccent : tokens.color.white,
        }}
      >
        {label}
      </Text>
    </Pressable>
  );
}
