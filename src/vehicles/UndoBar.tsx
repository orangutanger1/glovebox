import { Pressable, Text, View } from "react-native";
import { tokens } from "../design/tokens";

/** The bar a `useUndoableDelete` list shows while its undo window is open. */
export function UndoBar({
  message,
  action,
  onPress,
}: {
  message: string;
  action: string;
  onPress: () => void;
}) {
  return (
    <Pressable onPress={onPress}>
      <View
        style={{
          flexDirection: "row",
          justifyContent: "space-between",
          alignItems: "center",
          padding: tokens.space.md,
          borderRadius: tokens.radius.sm,
          backgroundColor: tokens.color.redWash,
          borderWidth: 1,
          borderColor: tokens.color.red,
        }}
      >
        <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{message}</Text>
        <Text style={{ ...tokens.text.legend, fontSize: 14, color: tokens.color.white }}>
          {action}
        </Text>
      </View>
    </Pressable>
  );
}
