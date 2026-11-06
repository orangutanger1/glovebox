import { Text } from "react-native";
import { tokens } from "./tokens";

/** A form's refusal, above its save button. Nothing when there is none. */
export function FormError({ message }: { message: string | null | undefined }) {
  if (!message) return null;
  return <Text style={{ ...tokens.text.body, color: tokens.color.red }}>{message}</Text>;
}
