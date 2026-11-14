import { Image, Pressable, Switch, Text, View } from "react-native";
import { Card } from "../design/Card";
import { Chip } from "../design/Chip";
import { Badge } from "../design/Badge";
import { Check } from "../design/Check";
import { tokens } from "../design/tokens";
import { t } from "../i18n";
import { symbolDef, type Answers, type Severity } from "./index";
import { SymbolIcon } from "./SymbolArt";

export type Crop = { uri: string; box: [number, number, number, number]; width: number; height: number };

const TONE: Record<Severity, "due" | "soon" | "ok"> = { stop: "due", soon: "soon", info: "ok" };

/** The action line: per level for symbols whose level depends on an answer. */
export function actionText(symbol: string, severity: Severity): string {
  const def = symbolDef(symbol);
  if (def && (def.flashingQuestion || def.colourDecides)) {
    return t(`warnings.symbol.${symbol}.action.${severity === "info" ? "soon" : severity}`);
  }
  return t(`warnings.symbol.${symbol}.action`);
}

/** A square around the detection, cut from the photo. */
function CropView({ crop, size }: { crop: Crop; size: number }) {
  const [x, y, w, h] = crop.box;
  const side = Math.max(w * crop.width, h * crop.height) * 1.6;
  const cx = (x + w / 2) * crop.width;
  const cy = (y + h / 2) * crop.height;
  const k = size / side;
  return (
    <View style={{ width: size, height: size, borderRadius: tokens.radius.sm, overflow: "hidden", backgroundColor: "#000" }}>
      <Image
        source={{ uri: crop.uri }}
        style={{ position: "absolute", width: crop.width * k, height: crop.height * k, left: size / 2 - cx * k, top: size / 2 - cy * k }}
      />
    </View>
  );
}

export function ResultCard({
  symbol,
  severity,
  crop,
  answers,
  onAnswer,
  addToTodo,
  remind,
  onToggleTodo,
  onToggleRemind,
  showTodo,
}: {
  symbol: string;
  severity: Severity;
  crop?: Crop;
  answers: Answers;
  onAnswer: (a: Answers) => void;
  addToTodo: boolean;
  remind: boolean;
  onToggleTodo: () => void;
  onToggleRemind: (on: boolean) => void;
  /** needsTodo for the current severity. */
  showTodo: boolean;
}) {
  const def = symbolDef(symbol);
  return (
    <Card>
      <View style={{ gap: tokens.space.md }}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: tokens.space.md }}>
          {crop ? <CropView crop={crop} size={64} /> : <SymbolIcon symbol={symbol} severity={severity} size={48} />}
          <View style={{ flex: 1, gap: tokens.space.xs }}>
            <Text style={{ ...tokens.text.heading, color: tokens.color.text }}>{t(`warnings.symbol.${symbol}.name`)}</Text>
            <Badge label={t(`warnings.severity.${severity}`)} tone={TONE[severity]} />
          </View>
          {crop ? <SymbolIcon symbol={symbol} severity={severity} size={32} /> : null}
        </View>
        <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{t(`warnings.symbol.${symbol}.meaning`)}</Text>

        {def?.flashingQuestion ? (
          <View style={{ gap: tokens.space.sm }}>
            <Text style={{ ...tokens.text.body, fontWeight: "600", color: tokens.color.text }}>{t("warnings.flashing.question")}</Text>
            <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
              {(["yes", "no", "unsure"] as const).map((a) => (
                <Chip key={a} label={t(`warnings.flashing.${a}`)} selected={answers.flashing === a} onPress={() => onAnswer({ ...answers, flashing: a })} />
              ))}
            </View>
          </View>
        ) : null}

        {def?.colourDecides ? (
          <View style={{ gap: tokens.space.sm }}>
            <Text style={{ ...tokens.text.body, fontWeight: "600", color: tokens.color.text }}>{t("warnings.colour.question")}</Text>
            <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
              {(["red", "amber"] as const).map((c) => (
                <Chip key={c} label={t(`warnings.colour.${c}`)} selected={answers.colour === c} onPress={() => onAnswer({ ...answers, colour: c })} />
              ))}
            </View>
          </View>
        ) : null}

        <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{actionText(symbol, severity)}</Text>

        {showTodo ? (
          <View style={{ gap: tokens.space.sm, borderTopWidth: 1, borderTopColor: tokens.color.hairline, paddingTop: tokens.space.md }}>
            <Pressable
              onPress={onToggleTodo}
              accessibilityRole="checkbox"
              accessibilityState={{ checked: addToTodo }}
              style={{ flexDirection: "row", alignItems: "center", gap: tokens.space.sm }}
            >
              {addToTodo ? (
                <Check filled />
              ) : (
                <View style={{ width: 22, height: 22, borderRadius: 11, borderWidth: 1.5, borderColor: tokens.color.textFaint }} />
              )}
              <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{t("warnings.result.addTodo")}</Text>
            </Pressable>
            {addToTodo ? (
              <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
                <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{t("warnings.result.remind")}</Text>
                <Switch value={remind} onValueChange={onToggleRemind} accessibilityLabel={t("warnings.result.remind")} />
              </View>
            ) : null}
          </View>
        ) : null}
      </View>
    </Card>
  );
}
