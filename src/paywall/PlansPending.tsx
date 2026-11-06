import { Pressable, Text } from "react-native";
import { tokens } from "../design/tokens";
import { t } from "../i18n";

/** Where the plans go while the store has not answered: "loading", or a
 *  tap to ask again. */
export function PlansPending({ loading, retry }: { loading: boolean; retry: () => void }) {
  return (
    <Pressable onPress={retry} disabled={loading} style={{ alignItems: "center", padding: tokens.space.md }}>
      <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>
        {loading ? t("paywall.loading") : t("paywall.retry")}
      </Text>
    </Pressable>
  );
}

/** The store's answer under the plans, when it has one to give. */
export function PaywallMessage({ msg }: { msg: string | null }) {
  if (msg === null) return null;
  return <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint, textAlign: "center" }}>{msg}</Text>;
}
