import { Chevron } from "../src/design/Chevron";
import { SwipeDeleteAction } from "../src/design/SwipeDeleteAction";
import { useCallback, useMemo, useState } from "react";
import { View, Text } from "react-native";
import { Swipeable } from "react-native-gesture-handler";
import { useFocusEffect, useRouter } from "expo-router";
import { logHref, vehicleHref } from "../src/routes";
import { Screen } from "../src/design/Screen";
import { Card } from "../src/design/Card";
import { Button } from "../src/design/Button";
import { Gauge } from "../src/design/Gauge";
import { Badge } from "../src/design/Badge";
import { Chip } from "../src/design/Chip";
import { ListRow } from "../src/design/ListRow";
import { PressableScale } from "../src/design/PressableScale";
import { tokens } from "../src/design/tokens";
import { listVehicles, type Vehicle } from "../src/db/vehicles";
import { listRecords } from "../src/db/records";
import { dueStates } from "../src/schedule/due";
import { getIntervals } from "../src/db/intervals";
import { t, formatNumber, formatDate } from "../src/i18n";
import { getDistanceUnit } from "../src/units";
import { formatDistance, distanceUnitLabel } from "../src/units/format";
import { serviceName } from "../src/schedule/names";
import { isRedesign } from "../src/design/theme";
import { RedesignHome } from "../src/redesign/Home";
import { LoggedMoment } from "../src/redesign/LoggedMoment";
import { useLoggedMoment } from "../src/mascot/celebrate";
import { heroFigure, nextFor, taskLogType, todayTasks, upcomingItems, vehicleView } from "../src/redesign/model";
import { NextUpCard, StatusLine, TodayList, UpcomingList } from "../src/classic/GarageSections";
import { pickVehicleToLog } from "../src/vehicles/logPicker";
import {
  QUICK_LOG,
  addVehicle,
  confirmDeleteVehicle,
  trackLogStart,
  useHomeFirstView,
} from "../src/vehicles/actions";

type Summary = { status: "due" | "soon" | "ok"; label: string; detail: string };

/** How much of the schedule the garage shows. Three rows is a next-up list; the
 *  whole schedule is the vehicle screen's job. */
const UPCOMING = 3;

/**
 * The worst status across a vehicle's tracked services, plus the readout that
 * explains it. A magnitude ("400 mi over") is more use at a glance than a date
 * the reader has to subtract from today.
 */
function summarize(vehicle: Vehicle): Summary {
  const records = listRecords(vehicle.id);
  const rank = { due: 2, soon: 1, ok: 0 } as const;
  const unit = getDistanceUnit();

  let best: Summary | null = null;

  // Which services are due is decided in one place (`dueStates`): an empty
  // interval — "Other", or an inspection in a market with no test — is a
  // service the app has no opinion about, and it never takes the headline
  // from a service that has one.
  for (const s of dueStates({
    records,
    intervals: getIntervals(),
    odometer: vehicle.odometer,
    unit,
    now: new Date().toISOString(),
  })) {
    if (best && rank[s.status] <= rank[best.status]) continue;

    const detail =
      s.status === "due" && s.overBy !== undefined
        ? t("garage.over", { distance: formatDistance(s.overBy, unit) })
        : s.status === "due"
          ? t("garage.dueNow")
          : s.dueAt
            ? formatDate(s.dueAt)
            : s.status === "soon"
              ? t("garage.dueSoon")
              : t("garage.onSchedule");
    best = { status: s.status, label: serviceName(s.type), detail };
  }

  // No record carries a known interval — say that, rather than claiming
  // nothing was logged when the user may have logged plenty.
  if (!best) {
    return records.length > 0
      ? {
          status: "ok",
          label: t("garage.noSchedule"),
          detail: t("garage.noSchedule.detail"),
        }
      : {
          status: "ok",
          label: t("garage.nothingLogged"),
          detail: t("garage.nothingLogged.detail"),
        };
  }
  return best;
}

/**
 * The home route. Arm A of `app_design` gets the redesign's Today / Garage;
 * arm B, and every install from before the test, the classic garage below.
 */
export default function Home() {
  return isRedesign() ? <RedesignHome /> : <Garage />;
}

function Garage() {
  const router = useRouter();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [msg, setMsg] = useState("");
  const [epoch, setEpoch] = useState(0);
  const moment = useLoggedMoment();
  const takeMoment = moment.take;

  useFocusEffect(
    useCallback(() => {
      setVehicles(listVehicles());
      setEpoch((n) => n + 1);
      takeMoment();
    }, [takeMoment])
  );

  useHomeFirstView();

  function onAdd() {
    return addVehicle(vehicles.length, router, setMsg);
  }

  // One vehicle: skip the picker and go straight to logging. With several,
  // the user has to say which car — sending them to the first vehicle's detail
  // screen silently picked one for them.
  // Any number of cars (since 2026-11-26): one goes straight to the form,
  // several ask which, the way Mascot's "+" does.
  function onLog() {
    pickVehicleToLog(
      vehicles,
      (vehicleId) => {
        trackLogStart("garage");
        router.push(logHref(vehicleId));
      },
      () => void onAdd()
    );
  }

  function logFor(vehicleId: string, type: string, source: string) {
    trackLogStart(source);
    router.push(logHref(vehicleId, type));
  }

  /**
   * Swiping a car out of the garage.
   *
   * The only way to do this used to be to open the car, scroll past its entire
   * service history and find the button under it — a long walk for the user
   * whose garage still holds a car they sold, and the wrong walk entirely for
   * the one who added a duplicate by mistake and wants it gone from the list
   * they are looking at. The gesture is the one the history rows already use,
   * so the garage is not teaching a second way to delete something.
   *
   * The confirmation is the vehicle screen's, word for word and by name. A
   * gesture is easier to make by accident than a button is to press by
   * accident, so the one action that takes a whole service history out of the
   * app has to ask the same question wherever it is started from. The row is
   * tombstoned rather than dropped, so the records stay in the CSV export.
   */
  function onDeleteVehicle(vehicle: Vehicle) {
    confirmDeleteVehicle(vehicle, () => setVehicles(listVehicles()));
  }

  const single = vehicles.length === 1;

  /**
   * Mascot's home, in Classic (2026-11-26): what is next, what is due today
   * and what is coming up, across every car, from the same model Mascot's
   * Today reads. Classic keeps its one garage screen; these sit above the cars.
   */
  const views = useMemo(() => {
    const intervals = getIntervals();
    const unit = getDistanceUnit();
    const now = new Date().toISOString();
    return vehicles.map((vehicle) =>
      vehicleView({ vehicle, records: listRecords(vehicle.id), intervals, unit, now })
    );
  }, [vehicles, epoch]);
  const tasks = todayTasks(views);
  const hero = heroFigure(views);
  const upcoming = upcomingItems(views).slice(0, UPCOMING * 2);
  const logged = views.reduce((n, v) => n + v.records.length, 0);
  const loggedView = moment.logged
    ? views.find((v) => v.vehicle.id === moment.logged?.vehicleId)
    : undefined;

  return (
    <Screen
      title={t("garage.title")}
      footer={
        <>
          {msg ? (
            <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{msg}</Text>
          ) : null}
          {vehicles.length > 0 ? <Button label={t("garage.logService")} onPress={onLog} /> : null}
          <Button
            label={t("garage.addVehicle")}
            variant={vehicles.length > 0 ? "secondary" : "primary"}
            onPress={onAdd}
          />
        </>
      }
    >
      {vehicles.length > 0 ? <StatusLine views={views} tasks={tasks} /> : null}
      {hero ? (
        <NextUpCard
          fig={hero}
          showCar={!single}
          onLog={() => logFor(hero.vehicleId, hero.type, "today_task")}
        />
      ) : null}
      {logged > 0 ? (
        <TodayList
          tasks={tasks}
          single={single}
          onLog={(task) => logFor(task.vehicleId, taskLogType(task), "today_task")}
          onOpen={(task) => router.push(vehicleHref(task.vehicleId))}
        />
      ) : null}
      {vehicles.length === 0 ? (
        <Card>
          <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
            {t("garage.empty")}
          </Text>
        </Card>
      ) : (
        vehicles.map((v) => {
          const s = summarize(v);
          return (
            <Swipeable
              key={v.id}
              renderRightActions={() => (
                <SwipeDeleteAction label={t("vehicle.swipe.delete")} onPress={() => onDeleteVehicle(v)} radius="md" />
              )}
            >
              <PressableScale
                accessibilityRole="button"
                onPress={() => router.push(vehicleHref(v.id))}
              >
                <Card status={s.status === "due" ? "overdue" : undefined}>
                  <View
                    style={{
                      flexDirection: "row",
                      alignItems: "flex-start",
                      justifyContent: "space-between",
                      gap: tokens.space.sm,
                    }}
                  >
                    <Text style={{ ...tokens.text.heading, color: tokens.color.text, flex: 1 }}>
                      {v.name}
                    </Text>
                    <View
                      style={{ flexDirection: "row", alignItems: "center", gap: tokens.space.sm }}
                    >
                      {s.status === "ok" ? null : (
                        <Badge
                          label={
                            s.status === "due"
                              ? t("garage.badge.overdue")
                              : t("garage.badge.dueSoon")
                          }
                          tone={s.status}
                        />
                      )}
                      <Chevron />
                    </View>
                  </View>

                  <View
                    style={{
                      flexDirection: "row",
                      justifyContent: "space-between",
                      alignItems: "flex-end",
                      paddingTop: tokens.space.xs,
                    }}
                  >
                    <Gauge
                      legend={s.label}
                      value={s.detail}
                      lamp={s.status === "due" ? true : s.status === "soon" ? false : undefined}
                    />
                    <Gauge
                      legend={t("garage.odometer")}
                      value={
                        v.odometer !== undefined
                          ? formatNumber(v.odometer)
                          : t("garage.odometer.notSet")
                      }
                      unit={v.odometer !== undefined ? distanceUnitLabel() : undefined}
                      align="right"
                    />
                  </View>
                </Card>
              </PressableScale>
            </Swipeable>
          );
        })
      )}

      {/* After the cars, not above them: with several cars, Next up, Today and
          Upcoming together pushed every car card below the first screen. */}
      <UpcomingList
        items={upcoming}
        single={single}
        onLog={(item) => logFor(item.vehicleId, item.type, "upcoming")}
      />

      {single ? (
        <>
          <View style={{ gap: tokens.space.sm }}>
            <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>
              {t("garage.quickLog")}
            </Text>
            {/* Chips rather than a second row of buttons: they open the log form
                with the service already chosen, which is the only step of it
                that is the same every time. */}
            <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
              {QUICK_LOG.map((type) => (
                <Chip
                  key={type}
                  label={serviceName(type)}
                  selected={false}
                  onPress={() => {
                    trackLogStart("garage_quick");
                    router.push(logHref(vehicles[0].id, type));
                  }}
                />
              ))}
            </View>
          </View>
        </>
      ) : null}

      {/* Last, and not in the header: costs are a thing you go and look at,
          not a thing you act on, so the row sits under the car's next services
          and the quick-log chips rather than between them and the car they
          belong to. The header already holds the one control (settings) this
          screen needs at a glance. Shown whenever there is a vehicle at all —
          an empty garage has nothing to price, and the screen behind this row
          would only be able to say so. */}
      {vehicles.length > 0 ? (
        <ListRow
          title={t("insights.open")}
          onPress={() => router.push("/insights")}
          right={<Chevron />}
        />
      ) : null}
      {/* Mounted only while showing: an idle moment needs no insets or timers. */}
      {moment.logged ? (
        <LoggedMoment
          visible
          service={moment.logged.service}
          next={loggedView ? nextFor(loggedView, moment.logged.service) : null}
          onDone={moment.clear}
        />
      ) : null}
    </Screen>
  );
}
