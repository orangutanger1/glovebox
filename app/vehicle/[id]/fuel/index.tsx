import { useCallback, useState } from "react";
import { View, Text, FlatList, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Swipeable } from "react-native-gesture-handler";
import { Stack, useLocalSearchParams, useRouter, useFocusEffect } from "expo-router";
import { fuelNewHref } from "../../../../src/routes";
import { Button } from "../../../../src/design/Button";
import { Glass } from "../../../../src/design/Glass";
import { ListRow } from "../../../../src/design/ListRow";
import { Badge } from "../../../../src/design/Badge";
import { tokens } from "../../../../src/design/tokens";
import {
  listFuelEntries,
  softDeleteFuelEntry,
  undoDeleteFuelEntry,
  type FuelRow,
} from "../../../../src/db/fuel";
import { formatVolume } from "../../../../src/fuel/format";
import { t } from "../../../../src/i18n";
import { fillSubtitle } from "../../../../src/vehicles/rows";
import { useUndoableDelete } from "../../../../src/vehicles/actions";

/**
 * Every fill for one vehicle.
 *
 * Its own screen rather than a longer block on the vehicle detail: after a few
 * months this is forty rows, and forty fill-ups above the service history would
 * bury the thing the app exists for.
 */
export default function FuelHistory() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [entries, setEntries] = useState<FuelRow[]>([]);

  const refresh = useCallback(() => setEntries(listFuelEntries(id)), [id]);

  useFocusEffect(refresh);

  const { undoId, onDelete, onUndo } = useUndoableDelete({
    remove: softDeleteFuelEntry,
    restore: undoDeleteFuelEntry,
    refresh,
  });

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: tokens.color.housing }} edges={["bottom"]}>
      <Stack.Screen options={{ title: t("fuel.history.title") }} />
      <FlatList
        data={entries}
        keyExtractor={(e) => e.id}
        contentContainerStyle={{
          ...tokens.layout.column,
          padding: tokens.space.md,
          paddingBottom: tokens.space.xxl + tokens.space.xl,
          gap: tokens.space.xs,
        }}
        ListEmptyComponent={
          <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
            {t("fuel.history.empty")}
          </Text>
        }
        renderItem={({ item }) => (
          <Swipeable
            renderRightActions={() => (
              <Pressable
                onPress={() => onDelete(item.id)}
                style={{
                  justifyContent: "center",
                  marginLeft: tokens.space.sm,
                  paddingHorizontal: tokens.space.md,
                  backgroundColor: tokens.color.red,
                  borderRadius: tokens.radius.sm,
                }}
              >
                <Text style={{ ...tokens.text.legend, color: tokens.color.white }}>
                  {t("fuel.swipe.delete")}
                </Text>
              </Pressable>
            )}
          >
            <ListRow
              title={formatVolume(item.volume)}
              subtitle={fillSubtitle(item)}
              status="ok"
              // Marked rather than left to be inferred: a part fill is the row a
              // user will want to find when a tank's figure looks wrong.
              right={
                item.full === 1 ? undefined : (
                  <Badge label={t("fuel.row.partial")} tone="soon" />
                )
              }
            />
          </Swipeable>
        )}
      />

      <Glass edge="top">
        <View style={{ padding: tokens.space.md, gap: tokens.space.sm }}>
          {undoId ? (
            <Pressable onPress={onUndo}>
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
                <Text style={{ ...tokens.text.body, color: tokens.color.text }}>
                  {t("fuel.deleted")}
                </Text>
                <Text style={{ ...tokens.text.legend, fontSize: 14, color: tokens.color.white }}>
                  {t("fuel.undo")}
                </Text>
              </View>
            </Pressable>
          ) : null}
          <Button label={t("fuel.log")} onPress={() => router.push(fuelNewHref(id))} />
        </View>
      </Glass>
    </SafeAreaView>
  );
}
