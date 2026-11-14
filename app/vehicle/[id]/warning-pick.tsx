import { Text } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../../../src/design/Screen";
import { tokens } from "../../../src/design/tokens";
import { t } from "../../../src/i18n";
import { SymbolGrid } from "../../../src/warnings/SymbolArt";
import { warningHref } from "../../../src/routes";

/** Every supported symbol, for anyone who'd rather not use the camera. A tap opens that symbol's card. */
export default function WarningPick() {
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  return (
    <Screen title={t("warnings.pick.title")}>
      <SymbolGrid onPick={(symbol) => id && router.replace(warningHref(id, symbol))} />
      <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint }}>{t("warnings.pick.none")}</Text>
    </Screen>
  );
}
