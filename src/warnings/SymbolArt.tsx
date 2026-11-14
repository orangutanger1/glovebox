import { Image, Pressable, Text, View } from "react-native";
import { tokens } from "../design/tokens";
import { t } from "../i18n";
import { SYMBOL_ART } from "./art";
import { SYMBOLS, type Severity } from "./catalog";
import { sortByUrgency } from "./index";

/** A symbol's glyph tinted by how urgent it is. */
export function SymbolIcon({ symbol, severity, size = 40 }: { symbol: string; severity: Severity; size?: number }) {
  const src = SYMBOL_ART[symbol];
  if (!src) return null;
  return <Image source={src} accessibilityIgnoresInvertColors style={{ width: size, height: size, tintColor: severityColour(severity) }} />;
}

export function severityColour(severity: Severity): string {
  if (severity === "stop") return tokens.color.red;
  if (severity === "soon") return tokens.redesign.amberText;
  return tokens.color.textMuted;
}

/** Every supported symbol, most urgent first, to tap by eye. */
export function SymbolGrid({ onPick }: { onPick: (symbol: string) => void }) {
  const symbols = sortByUrgency([...SYMBOLS]);
  return (
    <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
      {symbols.map((s) => (
        <Pressable
          key={s.id}
          onPress={() => onPick(s.id)}
          accessibilityRole="button"
          accessibilityLabel={t(`warnings.symbol.${s.id}.name`)}
          style={{
            width: "31%",
            alignItems: "center",
            gap: tokens.space.xs,
            paddingVertical: tokens.space.sm,
            borderRadius: tokens.radius.md,
            backgroundColor: tokens.color.surface,
            borderWidth: 1,
            borderColor: tokens.color.hairline,
          }}
        >
          <SymbolIcon symbol={s.id} severity={s.severity} />
          <Text style={{ ...tokens.text.caption, color: tokens.color.text, textAlign: "center" }} numberOfLines={2}>
            {t(`warnings.symbol.${s.id}.name`)}
          </Text>
        </Pressable>
      ))}
    </View>
  );
}
