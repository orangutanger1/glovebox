import { Text } from "react-native";
import { tokens } from "./tokens";

/** The row's "this opens something" mark. */
export function Chevron() {
  return <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>›</Text>;
}
