import { Pressable, Text, View } from "react-native";
import { Panel } from "../design/Surface";
import { ListRow } from "../design/ListRow";
import { statusInk, tokens } from "../design/tokens";
import { t, formatDueIn } from "../i18n";
import { serviceName } from "../schedule/names";
import type { HeroFigure, TodayTask, VehicleView } from "../redesign/model";
import { garageMood } from "../redesign/model";
import { taskDetail, taskTitle } from "../redesign/copy";
import { heroLines } from "../redesign/HeroCard";
import { CheckButton, LifeBar } from "../redesign/ui";

/**
 * Classic's share of Mascot's home (2026-11-26: Classic took Mascot's
 * features, in its own look and on its one garage screen). The logic is
 * Mascot's (`src/redesign/model.ts`, `copy.ts`); only the drawing is Classic's:
 * the dark panels, list rows and legends the garage already uses, and no
 * mascot or stickers.
 */

function Legend({ children }: { children: string }) {
  return <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{children}</Text>;
}

/** One line under the title: what the garage needs, in Classic's voice. */
export function StatusLine({ views, tasks }: { views: readonly VehicleView[]; tasks: readonly TodayTask[] }) {
  const mood = garageMood(views);
  const overdue = tasks.filter((x) => x.status === "due").length;
  const soon = tasks.length - overdue;
  const line =
    mood === "sleepy"
      ? t("garage.status.sleepy")
      : mood === "worried"
        ? t("redesign.status.worried", { count: overdue })
        : mood === "heads-up"
          ? t("redesign.status.headsUp", { count: soon })
          : t("redesign.status.happy");
  return <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{line}</Text>;
}

/** The most urgent service as one figure. The card logs it. */
export function NextUpCard({ fig, showCar, onLog }: { fig: HeroFigure; showCar: boolean; onLog: () => void }) {
  const { status, label, figure, unit, caption } = heroLines(fig, showCar);
  return (
    <View style={{ gap: tokens.space.sm }}>
      <Legend>{t("redesign.hero.next")}</Legend>
      <Pressable
        onPress={onLog}
        accessibilityRole="button"
        accessibilityLabel={t("redesign.check", { service: serviceName(fig.type) })}
        accessibilityHint={`${label}. ${figure} ${unit}.${caption ? ` ${caption}.` : ""}`}
      >
        {({ pressed }) => (
          <Panel>
            <View style={{ padding: tokens.space.md, gap: tokens.space.xs, opacity: pressed ? 0.85 : 1 }}>
              <Text style={{ ...tokens.text.legend, color: statusInk(status) }} numberOfLines={1}>
                {label}
              </Text>
              <View style={{ flexDirection: "row", alignItems: "baseline", gap: tokens.space.sm, flexWrap: "wrap" }}>
                <Text
                  style={{ ...tokens.text.readout, fontSize: 40, lineHeight: 46, color: tokens.color.text }}
                  adjustsFontSizeToFit
                  numberOfLines={1}
                >
                  {figure}
                </Text>
                <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{unit}</Text>
              </View>
              {fig.kind === "over" ? <LifeBar value={1} status="due" /> : null}
              {caption ? (
                <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>{caption}</Text>
              ) : null}
            </View>
          </Panel>
        )}
      </Pressable>
    </View>
  );
}

/**
 * What's due across every car, each with a check that logs it. With nothing
 * logged yet the garage's empty states already say so, and this stays out.
 */
export function TodayList({
  tasks,
  single,
  onLog,
  onOpen,
}: {
  tasks: readonly TodayTask[];
  single: boolean;
  onLog: (task: TodayTask) => void;
  onOpen: (task: TodayTask) => void;
}) {
  return (
    <View style={{ gap: tokens.space.xs }}>
      <Legend>{t("redesign.todayTasks")}</Legend>
      {tasks.length === 0 ? (
        <Panel>
          <View style={{ padding: tokens.space.md, gap: 2 }}>
            <Text style={{ ...tokens.text.body, fontWeight: "600", color: tokens.color.text }}>
              {t("redesign.allDone.title")}
            </Text>
            <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>{t("redesign.allDone.body")}</Text>
          </View>
        </Panel>
      ) : (
        tasks.map((task) => (
          <ListRow
            key={`${task.vehicleId}:${task.type}`}
            title={taskTitle(task)}
            subtitle={
              single ? taskDetail(task) : t("redesign.task.on", { vehicle: task.vehicleName, detail: taskDetail(task) })
            }
            status={task.status === "due" ? "overdue" : "soon"}
            onPress={() => onOpen(task)}
            right={
              <CheckButton
                status={task.status}
                label={t("redesign.check", { service: taskTitle(task) })}
                onPress={() => onLog(task)}
              />
            }
          />
        ))
      )}
    </View>
  );
}

type Upcoming = { vehicleId: string; vehicleName: string; type: string; dueAt: string };

/** Every dated service still on schedule, soonest first, across every car.
 *  Mascot draws this as a road; Classic as the list it always used. */
export function UpcomingList({
  items,
  single,
  onLog,
}: {
  items: readonly Upcoming[];
  single: boolean;
  onLog: (item: Upcoming) => void;
}) {
  if (items.length === 0) return null;
  return (
    <View style={{ gap: tokens.space.xs }}>
      <Legend>{t("redesign.segment.upcoming")}</Legend>
      {items.map((item) => (
        <ListRow
          key={`${item.vehicleId}:${item.type}`}
          title={single ? serviceName(item.type) : `${serviceName(item.type)} · ${item.vehicleName}`}
          subtitle={formatDueIn(item.dueAt)}
          onPress={() => onLog(item)}
        />
      ))}
    </View>
  );
}
