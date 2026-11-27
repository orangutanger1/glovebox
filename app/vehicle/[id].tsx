import { UndoBar } from "../../src/vehicles/UndoBar";
import { SwipeDeleteAction } from "../../src/design/SwipeDeleteAction";
import { useCallback, useMemo, useState } from "react";
import {
  checkinHref,
  documentHref,
  editHref,
  explainHref,
  fuelHref,
  fuelNewHref,
  logHref,
} from "../../src/routes";
import { View, Text, FlatList, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Swipeable } from "react-native-gesture-handler";
import { Stack, useLocalSearchParams, useRouter, useFocusEffect } from "expo-router";
import { Button } from "../../src/design/Button";
import { Gauge } from "../../src/design/Gauge";
import { Glass } from "../../src/design/Glass";
import { Panel } from "../../src/design/Surface";
import { ListRow } from "../../src/design/ListRow";
import { Badge } from "../../src/design/Badge";
import { tokens } from "../../src/design/tokens";
import { getVehicle, type Vehicle } from "../../src/db/vehicles";
import {
  listRecords,
  softDeleteRecord,
  undoDelete,
  type ServiceRecord,
} from "../../src/db/records";
import { listFuelEntries, type FuelRow } from "../../src/db/fuel";
import { formatVolume } from "../../src/fuel/format";
import { dueStates } from "../../src/schedule/due";
import { getIntervals } from "../../src/db/intervals";
import { t, formatNumber, formatDate } from "../../src/i18n";
import { getDistanceUnit } from "../../src/units";
import { formatDistance, distanceUnitLabel } from "../../src/units/format";
import { serviceName } from "../../src/schedule/names";
import { RecallsSection } from "../../src/recalls/RecallsSection";
import { WarningEntry, WarningItems } from "../../src/warnings/WarningSection";
import { GloveboxSection } from "../../src/documents/GloveboxSection";
import { listDocuments, type GloveboxDocument } from "../../src/db/documents";
import { formatTread, latestTread, treadStatus } from "../../src/tires/tread";
import { FuelSummary, fillSubtitle, recordSubtitle } from "../../src/vehicles/rows";
import { isRedesign } from "../../src/design/theme";
import { RedesignVehicle } from "../../src/redesign/VehicleScreen";
import { CarHero } from "../../src/carlook/CarHero";
import { LoggedMoment } from "../../src/redesign/LoggedMoment";
import { useLoggedMoment } from "../../src/mascot/celebrate";
import { nextFor, vehicleView } from "../../src/redesign/model";
import { Segmented } from "../../src/redesign/ui";
import { CarePlan, NextServiceCard } from "../../src/classic/VehicleSections";
import { hasExplainer } from "../../src/explain";
import {
  RECENT_FILLS,
  confirmDeleteVehicle,
  leaveDeletedVehicle,
  useUndoableDelete,
  vehicleSpec,
} from "../../src/vehicles/actions";

type DueItem = { type: string; status: "due" | "soon"; line: string };

function dueItems(vehicle: Vehicle, records: ServiceRecord[]): DueItem[] {
  const unit = getDistanceUnit();
  const items: DueItem[] = [];

  for (const s of dueStates({
    records,
    intervals: getIntervals(),
    odometer: vehicle.odometer,
    unit,
    now: new Date().toISOString(),
  })) {
    if (s.status === "ok") continue;
    const line =
      s.status === "due" && s.overBy !== undefined
        ? t("vehicle.over", { distance: formatDistance(s.overBy, unit) })
        : s.dueAt
          ? t("vehicle.dueOn", { date: formatDate(s.dueAt) })
          : s.status === "due"
            ? t("vehicle.dueNow")
            : t("vehicle.dueSoon");
    items.push({ type: s.type, status: s.status, line });
  }
  // Worn tread is due on its own clock, not the rotation's: only a low
  // reading earns a row, and a healthy one stays in the history.
  const tread = latestTread(records);
  const worn = tread ? treadStatus(tread.mm) : "ok";
  if (tread && worn !== "ok") {
    items.push({
      type: "tread",
      status: worn,
      line: t(worn === "due" ? "vehicle.tread.replaceNow" : "vehicle.tread.replaceSoon", {
        depth: formatTread(tread.mm, unit),
      }),
    });
  }
  return items;
}

function SectionLegend({ children }: { children: string }) {
  return (
    <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{children}</Text>
  );
}

/** Arm A of `app_design` gets the redesign's vehicle screen; arm B, and every
 *  install from before the test, the classic one below. */
export default function VehicleRoute() {
  return isRedesign() ? <RedesignVehicle /> : <VehicleDetail />;
}

function VehicleDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const [vehicle, setVehicle] = useState<Vehicle | null>(null);
  const [records, setRecords] = useState<ServiceRecord[]>([]);
  const [fuel, setFuel] = useState<FuelRow[]>([]);
  const [documents, setDocuments] = useState<GloveboxDocument[]>([]);
  // Mascot's three panes, in Classic since 2026-11-26.
  const [pane, setPane] = useState<"todo" | "plan" | "history">("todo");
  const moment = useLoggedMoment();
  const takeMoment = moment.take;

  const refresh = useCallback(() => {
    setVehicle(getVehicle(id));
    setRecords(listRecords(id));
    setFuel(listFuelEntries(id));
    setDocuments(listDocuments(id));
  }, [id]);

  useFocusEffect(
    useCallback(() => {
      refresh();
      takeMoment();
    }, [refresh, takeMoment])
  );

  const { undoId, onDelete, onUndo } = useUndoableDelete({
    remove: softDeleteRecord,
    restore: undoDelete,
    refresh,
  });

  function onDeleteVehicle() {
    if (!vehicle) return;
    confirmDeleteVehicle(vehicle, () => leaveDeletedVehicle(router));
  }

  const due = vehicle ? dueItems(vehicle, records) : [];
  const spec = vehicleSpec(vehicle);
  const lastService = records[0];
  const intervals = useMemo(() => getIntervals(), [records]);
  const view = vehicle
    ? vehicleView({ vehicle, records, intervals, unit: getDistanceUnit(), now: new Date().toISOString() })
    : null;

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: tokens.color.housing }} edges={["bottom"]}>
      {/* The header is the only place the vehicle is named, so it is set from
          the row rather than left as the route pattern — and because it is the
          name on the glass, it is also the control that changes it. Renaming
          used to be a button under the whole service history, which is a long
          way to scroll to fix a typo; the name is where anyone looks for it
          first, and putting the control on the thing it edits is one fewer
          button on a screen that already has four. `title` is kept in step
          because it is what the screens pushed from here put on their back
          chevron. */}
      <Stack.Screen
        options={{
          title: vehicle?.name ?? t("vehicle.title"),
          headerTitle: () => (
            <Pressable
              onPress={vehicle ? () => router.push(editHref(id)) : undefined}
              disabled={!vehicle}
              hitSlop={12}
              accessibilityRole="button"
              accessibilityLabel={t("vehicle.edit.title")}
              style={{ flexDirection: "row", alignItems: "center", gap: tokens.space.xs }}
            >
              {({ pressed }) => (
                <>
                  <Text
                    numberOfLines={1}
                    style={{
                      ...tokens.text.heading,
                      color: pressed ? tokens.color.textMuted : tokens.color.text,
                    }}
                  >
                    {vehicle?.name ?? t("vehicle.title")}
                  </Text>
                  {/* The affordance, and the whole of it. A name that can be
                      edited has to say so, and a pencil says it in the space a
                      header has — which is not enough space for a word, in any
                      of eleven languages. */}
                  {vehicle ? (
                    <Text
                      style={{
                        ...tokens.text.caption,
                        color: pressed ? tokens.color.text : tokens.color.textMuted,
                      }}
                    >
                      {"\u270E"}
                    </Text>
                  ) : null}
                </>
              )}
            </Pressable>
          ),
        }}
      />
      <FlatList
        data={pane === "history" ? records : []}
        keyExtractor={(r) => r.id}
        contentContainerStyle={{
          ...tokens.layout.column,
          // The same lg gutter every `Screen` uses, so the car's page does not
          // sit 8px wider than the garage it was opened from.
          paddingHorizontal: tokens.space.lg,
          paddingTop: tokens.space.md,
          paddingBottom: tokens.space.xxl + tokens.space.xl,
          gap: tokens.space.xs,
        }}
        ListHeaderComponent={
          <View style={{ gap: tokens.space.md, paddingBottom: tokens.space.md }}>
            {/* Classic+ car picture; renders nothing while its flag is off. */}
            <CarHero vehicleId={id} vehicle={vehicle} />
            {/* The cluster: everything the driver wants without scrolling. */}
            <Panel>
              <View style={{ padding: tokens.space.md, gap: tokens.space.md }}>
                <View
                  style={{ flexDirection: "row", justifyContent: "space-between", gap: tokens.space.md }}
                >
                  <Gauge
                    legend={t("vehicle.odometer")}
                    value={
                      vehicle?.odometer !== undefined
                        ? formatNumber(vehicle.odometer)
                        : t("vehicle.odometer.notSet")
                    }
                    unit={vehicle?.odometer !== undefined ? distanceUnitLabel() : undefined}
                  />
                  <Gauge
                    legend={t("vehicle.lastService")}
                    value={
                      lastService
                        ? formatDate(lastService.performed_at)
                        : t("vehicle.lastService.none")
                    }
                    align="right"
                  />
                </View>
                {/* The spec line, and beside it the way to give the app a new
                    reading — the same screen the monthly check-in opens. */}
                <View
                  style={{
                    flexDirection: "row",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: tokens.space.md,
                  }}
                >
                  <Text
                    style={{ ...tokens.text.caption, color: tokens.color.textFaint, flexShrink: 1 }}
                  >
                    {spec}
                  </Text>
                  {vehicle ? (
                    <Pressable
                      onPress={() => router.push(checkinHref(id, "vehicle"))}
                      accessibilityRole="button"
                      hitSlop={8}
                    >
                      {({ pressed }) => (
                        <Text
                          style={{
                            ...tokens.text.legend,
                            color: pressed ? tokens.color.text : tokens.color.textMuted,
                          }}
                        >
                          {t("checkin.update")}
                        </Text>
                      )}
                    </Pressable>
                  ) : null}
                </View>
              </View>
            </Panel>

            {vehicle ? <NextServiceCard next={view?.next} onLog={(type) => router.push(logHref(id, type))} /> : null}

            <Segmented
              items={[
                { value: "todo", label: t("redesign.car.tab.todo") },
                { value: "plan", label: t("redesign.car.tab.plan") },
                { value: "history", label: t("redesign.car.tab.history") },
              ]}
              value={pane}
              onChange={setPane}
            />

            {pane === "todo" ? (
              <>
            {/* Open dashboard lights head the Due list, and draw it on their own when nothing else is due. */}
            {due.length === 0 ? (
              <WarningItems vehicleId={id} legend={<SectionLegend>{t("vehicle.due")}</SectionLegend>} />
            ) : null}
            {due.length > 0 ? (
              <View style={{ gap: tokens.space.xs }}>
                <SectionLegend>{t("vehicle.due")}</SectionLegend>
                <WarningItems vehicleId={id} />
                {due.map((d) => (
                  <ListRow
                    key={d.type}
                    title={d.type === "tread" ? t("vehicle.tread.title") : serviceName(d.type)}
                    subtitle={d.line}
                    status={d.status === "due" ? "overdue" : "soon"}
                    onPress={
                      hasExplainer(d.type) ? () => router.push(explainHref(d.type, "due_row", id)) : undefined
                    }
                    right={
                      <Badge
                        label={d.status === "due" ? t("vehicle.badge.overdue") : t("vehicle.badge.soon")}
                        tone={d.status}
                      />
                    }
                  />
                ))}
              </View>
            ) : null}

            {/* NHTSA's recalls for this model year, US only; draws nothing
                when there is nothing it can honestly say. */}
            <WarningEntry vehicleId={id} />
            {vehicle ? <RecallsSection vehicle={vehicle} /> : null}

            {/* The papers: above fuel, because a lapsing policy is a date the
                owner has to act on and a fill-up is not. */}
            {vehicle ? (
              <GloveboxSection
                documents={documents}
                onOpen={(d) => router.push(documentHref(id, d.id))}
                onAdd={() => router.push(documentHref(id))}
              />
            ) : null}
              </>
            ) : null}

            {pane === "plan" && view ? (
              <CarePlan
                view={view}
                intervals={intervals}
                onOdometerGap={() => router.push(checkinHref(id, "plan"))}
                onLog={(type) => router.push(logHref(id, type))}
                onExplain={(type, due) => router.push(explainHref(type, due ? "due_row" : "service_row", id))}
                onEditIntervals={() => router.push("/intervals")}
              />
            ) : null}

            {pane === "history" ? (
              <>

            {/* A section of its own, never interleaved with the history below.
                After a few months this is forty fill-ups, and an oil change
                buried among them is the log the app exists for, lost. */}
            <View style={{ gap: tokens.space.xs }}>
              <SectionLegend>{t("fuel.title")}</SectionLegend>
              <Panel>
                <View style={{ padding: tokens.space.md }}>
                  <FuelSummary entries={fuel} />
                </View>
              </Panel>
              {fuel.slice(0, RECENT_FILLS).map((f) => (
                <ListRow
                  key={f.id}
                  title={formatVolume(f.volume)}
                  subtitle={fillSubtitle(f)}
                  status="ok"
                />
              ))}
              {fuel.length > RECENT_FILLS ? (
                // A link-sized label with a finger-sized target, and the same
                // chevron every other "goes somewhere" row carries.
                <Pressable
                  onPress={() => router.push(fuelHref(id))}
                  accessibilityRole="button"
                  hitSlop={8}
                  style={{ paddingVertical: tokens.space.sm }}
                >
                  {({ pressed }) => {
                    const color = pressed ? tokens.color.text : tokens.color.textMuted;
                    return (
                      <View style={{ flexDirection: "row", gap: tokens.space.xs }}>
                        <Text style={{ ...tokens.text.legend, color }}>{t("fuel.seeAll")}</Text>
                        <Text style={{ ...tokens.text.legend, color }}>›</Text>
                      </View>
                    );
                  }}
                </Pressable>
              ) : null}
            </View>

            <SectionLegend>{t("vehicle.history")}</SectionLegend>
              </>
            ) : null}
          </View>
        }
        ListEmptyComponent={
          pane === "history" ? (
            <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
              {t("vehicle.history.empty")}
            </Text>
          ) : null
        }
        ListFooterComponent={
          vehicle && pane === "history" ? (
            // Delete, alone. The rename that used to sit above it is the header
            // now: it belongs on the name it changes, and the two were a pair
            // only in the sense that both change what the vehicle is — one of
            // them is a typo correction and the other takes a whole service
            // history with it, and they should not have been a tap apart.
            <View style={{ paddingTop: tokens.space.xl }}>
              <Button label={t("vehicle.deleteVehicle")} variant="danger" onPress={onDeleteVehicle} />
            </View>
          ) : null
        }
        renderItem={({ item }) => (
          <Swipeable
            renderRightActions={() => (
              <SwipeDeleteAction label={t("vehicle.swipe.delete")} onPress={() => onDelete(item.id)} radius="sm" />
            )}
          >
            <ListRow
              title={serviceName(item.service_type)}
              subtitle={recordSubtitle(item)}
              status="ok"
              onPress={
                hasExplainer(item.service_type)
                  ? () => router.push(explainHref(item.service_type, "service_row", id))
                  : undefined
              }
            />
          </Swipeable>
        )}
      />

      {/* The undo bar sits above the action rather than replacing it — losing
          the primary button for eight seconds after a delete is its own bug. */}
      <Glass edge="top">
        <View
          style={{
            ...tokens.layout.column,
            paddingHorizontal: tokens.space.lg,
            paddingTop: tokens.space.md,
            paddingBottom: tokens.space.sm,
            gap: tokens.space.sm,
          }}
        >
          {undoId ? (
            <UndoBar message={t("vehicle.serviceDeleted")} action={t("vehicle.undo")} onPress={onUndo} />
          ) : null}
          {/* Two actions, equal width. Logging fuel happens weekly and logging
              a service yearly, so the fuel button cannot be buried — but the
              service log is what the app is, so it keeps the primary weight. */}
          <View style={{ flexDirection: "row", gap: tokens.space.sm }}>
            <View style={{ flex: 1 }}>
              <Button
                label={t("vehicle.logService")}
                onPress={() => router.push(logHref(id))}
              />
            </View>
            <View style={{ flex: 1 }}>
              <Button
                label={t("fuel.log")}
                variant="secondary"
                onPress={() => router.push(fuelNewHref(id))}
              />
            </View>
          </View>
        </View>
      </Glass>

      {moment.logged ? (
        <LoggedMoment
          visible
          service={moment.logged.service}
          next={view ? nextFor(view, moment.logged.service) : null}
          onDone={moment.clear}
        />
      ) : null}
    </SafeAreaView>
  );
}
