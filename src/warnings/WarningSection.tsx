import { useCallback, useEffect, useState } from "react";
import { Modal, Pressable, Switch, Text, View } from "react-native";
import { useFocusEffect, useRouter } from "expo-router";
import { ListRow } from "../design/ListRow";
import { Badge } from "../design/Badge";
import { Button } from "../design/Button";
import { Panel } from "../design/Surface";
import { tokens } from "../design/tokens";
import { formatDate, t } from "../i18n";
import { track } from "../analytics";
import { onDataChanged } from "../db/changes";
import { openWarnings, resolveWarning, setRemind, type WarningLight } from "../db/warnings";
import { warningHref } from "../routes";
import { actionText } from "./ResultCard";
import { SymbolIcon } from "./SymbolArt";

const TONE = { stop: "due", soon: "soon", info: "ok" } as const;

/** The "Dashboard light?" row, beside the recalls section in both arms. */
export function WarningEntry({ vehicleId }: { vehicleId: string }) {
  const router = useRouter();
  return (
    <ListRow
      title={t("warnings.entry.title")}
      subtitle={t("warnings.entry.body")}
      onPress={() => router.push(warningHref(vehicleId))}
    />
  );
}

function useOpenWarnings(vehicleId: string): WarningLight[] {
  const [items, setItems] = useState<WarningLight[]>(() => (vehicleId ? openWarnings(vehicleId) : []));
  const load = useCallback(() => {
    if (vehicleId) setItems(openWarnings(vehicleId));
  }, [vehicleId]);
  useFocusEffect(load);
  useEffect(() => onDataChanged(load), [load]);
  return items;
}

/**
 * The car's open warning lights as rows (classic: top of the Due list; arm A: top of the To-do pane). A row opens
 * a sheet with the card, the Remind switch and "Mark fixed". Draws nothing when there are none.
 */
export function WarningItems({ vehicleId, legend }: { vehicleId: string; legend?: React.ReactNode }) {
  const items = useOpenWarnings(vehicleId);
  const [open, setOpen] = useState<WarningLight | null>(null);
  if (items.length === 0) return null;
  return (
    <View style={{ gap: tokens.space.xs }}>
      {legend}
      {items.map((w) => (
        <ListRow
          key={w.id}
          title={t(`warnings.symbol.${w.symbol}.name`)}
          subtitle={w.due_at ? t("warnings.item.due", { date: formatDate(w.due_at) }) : t("warnings.item.found", { date: formatDate(w.found_at) })}
          status={w.severity === "stop" ? "overdue" : "soon"}
          left={<SymbolIcon symbol={w.symbol} severity={w.severity} size={28} />}
          right={<Badge label={t(`warnings.severity.${w.severity}`)} tone={TONE[w.severity]} />}
          onPress={() => setOpen(w)}
        />
      ))}
      <WarningSheet item={open} onClose={() => setOpen(null)} />
    </View>
  );
}

function WarningSheet({ item, onClose }: { item: WarningLight | null; onClose: () => void }) {
  const [remind, setRemindState] = useState(true);
  useEffect(() => setRemindState(item?.remind === 1), [item]);
  if (!item) return null;
  return (
    <Modal visible animationType="slide" presentationStyle="pageSheet" onRequestClose={onClose}>
      <View style={{ flex: 1, backgroundColor: tokens.color.housing, padding: tokens.space.lg, gap: tokens.space.md }}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: tokens.space.md }}>
          <SymbolIcon symbol={item.symbol} severity={item.severity} size={48} />
          <View style={{ flex: 1, gap: tokens.space.xs }}>
            <Text style={{ ...tokens.text.heading, color: tokens.color.text }}>{t(`warnings.symbol.${item.symbol}.name`)}</Text>
            <Badge label={t(`warnings.severity.${item.severity}`)} tone={TONE[item.severity]} />
          </View>
        </View>
        <Panel>
          <View style={{ padding: tokens.space.md, gap: tokens.space.sm }}>
            <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{t(`warnings.symbol.${item.symbol}.meaning`)}</Text>
            <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{actionText(item.symbol, item.severity)}</Text>
          </View>
        </Panel>
        <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
          <Text style={{ ...tokens.text.body, color: tokens.color.text }}>{t("warnings.result.remind")}</Text>
          <Switch
            value={remind}
            accessibilityLabel={t("warnings.result.remind")}
            onValueChange={(on) => {
              setRemindState(on);
              setRemind(item.id, on);
              track("warning_remind_changed", { symbol: item.symbol, remind: on });
            }}
          />
        </View>
        <Button
          label={t("warnings.item.fixed")}
          onPress={() => {
            resolveWarning(item.id, "fixed");
            track("warning_resolved", { symbol: item.symbol, how: "fixed" });
            onClose();
          }}
        />
        <Pressable onPress={onClose} accessibilityRole="button" style={{ alignSelf: "center", padding: tokens.space.sm }}>
          <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{t("warnings.result.done")}</Text>
        </Pressable>
      </View>
    </Modal>
  );
}
