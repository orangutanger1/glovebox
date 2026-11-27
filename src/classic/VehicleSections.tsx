import type { ReactNode } from "react";
import { Pressable, Text, View } from "react-native";
import { Panel } from "../design/Surface";
import { statusInk, tokens } from "../design/tokens";
import { t, formatDate } from "../i18n";
import { serviceName } from "../schedule/names";
import { hasExplainer } from "../explain";
import type { DueState } from "../schedule/due";

import { byUrgency, PLAN_BASIS, planCompleteness, type VehicleView } from "../redesign/model";
import { statusHeading, whenLabel } from "../redesign/copy";
import { LifeBar } from "../redesign/ui";

/**
 * Classic's share of Mascot's vehicle screen (2026-11-26): the next-service
 * card and the care plan, drawn in Classic's panels and legends with no
 * stickers or mascot. The logic is Mascot's (`src/redesign/model.ts`).
 */

function Legend({ children, right }: { children: string; right?: ReactNode }) {
  return (
    <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
      <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{children}</Text>
      {right}
    </View>
  );
}

function Link({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" hitSlop={8}>
      {({ pressed }) => (
        <Text style={{ ...tokens.text.legend, color: pressed ? tokens.color.text : tokens.color.textMuted }}>
          {`${label} ›`}
        </Text>
      )}
    </Pressable>
  );
}

/** The next thing the car needs, and when it was last done. Tapping logs it;
 *  with nothing logged yet, it asks for the last service. */
export function NextServiceCard({ next, onLog }: { next: DueState | undefined; onLog: (type?: string) => void }) {
  return (
    <Pressable onPress={() => onLog(next?.type)} accessibilityRole="button">
      {({ pressed }) => (
        <Panel>
          <View style={{ padding: tokens.space.md, gap: 2, opacity: pressed ? 0.85 : 1 }}>
            {next ? (
              <>
                <Text style={{ ...tokens.text.legend, color: statusInk(next.status) }}>{statusHeading(next.status)}</Text>
                <Text style={{ ...tokens.text.heading, color: tokens.color.text }}>
                  {t("redesign.car.next", { service: serviceName(next.type), when: whenLabel(next) })}
                </Text>
                <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>
                  {t("redesign.car.last", { date: formatDate(next.last.performed_at) })}
                </Text>
              </>
            ) : (
              <Text style={{ ...tokens.text.body, fontWeight: "600", color: tokens.color.text }}>
                {t("redesign.car.firstLog")}
              </Text>
            )}
          </View>
        </Panel>
      )}
    </Pressable>
  );
}

/**
 * Every interval and how much of it is left, how complete the plan is, and the
 * one thing that would make it more accurate. The bars are the share of the
 * user's own interval left, never a score.
 */
export function CarePlan({
  view,
  intervals,
  onOdometerGap,
  onLog,
  onExplain,
  onEditIntervals,
}: {
  view: VehicleView;
  intervals: Record<string, unknown>;
  onOdometerGap: () => void;
  onLog: (type: string) => void;
  onExplain: (type: string, due: boolean) => void;
  onEditIntervals: () => void;
}) {
  const plan = planCompleteness(view);
  const tracked = [...view.states].sort(byUrgency);
  const trackedTypes = new Set(tracked.map((s) => s.type));
  const untracked = PLAN_BASIS.filter((type) => !trackedTypes.has(type) && intervals[type]);
  const gap = plan.gap;

  return (
    <View style={{ gap: tokens.space.md }}>
      <Pressable
        disabled={!gap}
        onPress={() => (gap?.kind === "odometer" ? onOdometerGap() : gap?.kind === "service" ? onLog(gap.type) : undefined)}
        accessibilityRole={gap ? "button" : undefined}
      >
        <Panel>
          <View style={{ padding: tokens.space.md, gap: tokens.space.xs }}>
            <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{t("redesign.car.basedOn")}</Text>
            <Text style={{ ...tokens.text.heading, color: tokens.color.text }}>
              {t("redesign.car.complete", { percent: plan.percent })}
            </Text>
            <LifeBar value={plan.percent / 100} status="ok" />
            {gap ? (
              <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>
                {gap.kind === "odometer"
                  ? t("redesign.car.gap.odometer")
                  : t("redesign.car.gap.service", { service: serviceName(gap.type) })}
              </Text>
            ) : null}
          </View>
        </Panel>
      </Pressable>

      <View style={{ gap: tokens.space.xs }}>
        <Legend right={<Link label={t("redesign.car.editIntervals")} onPress={onEditIntervals} />}>
          {t("redesign.car.health")}
        </Legend>
        <Panel>
          <View style={{ padding: tokens.space.md, gap: tokens.space.sm }}>
            {tracked.map((s) => {
              const left = view.lives.find((l) => l.type === s.type)?.left ?? null;
              const explainable = hasExplainer(s.type);
              return (
                <Pressable
                  key={s.type}
                  disabled={!explainable}
                  onPress={() => onExplain(s.type, s.status !== "ok")}
                  accessibilityRole={explainable ? "button" : undefined}
                  style={({ pressed }) => ({ gap: 6, paddingVertical: 2, opacity: pressed ? 0.7 : 1 })}
                >
                  <View style={{ flexDirection: "row", justifyContent: "space-between", gap: tokens.space.sm }}>
                    <Text style={{ ...tokens.text.body, color: tokens.color.text, flex: 1 }}>{serviceName(s.type)}</Text>
                    <Text
                      style={{
                        ...tokens.text.caption,
                        ...tokens.text.numeric,
                        color: s.status === "due" ? tokens.color.red : tokens.color.textMuted,
                      }}
                    >
                      {whenLabel(s)}
                    </Text>
                  </View>
                  {left !== null ? <LifeBar value={left} status={s.status} /> : null}
                </Pressable>
              );
            })}
            {untracked.map((type) => (
              <Pressable key={type} onPress={() => onLog(type)} accessibilityRole="button">
                {({ pressed }) => (
                  <View
                    style={{
                      flexDirection: "row",
                      justifyContent: "space-between",
                      paddingVertical: 2,
                      opacity: pressed ? 0.7 : 1,
                    }}
                  >
                    <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{serviceName(type)}</Text>
                    <Text style={{ ...tokens.text.caption, color: tokens.color.textFaint }}>
                      {t("redesign.car.notLogged")}
                    </Text>
                  </View>
                )}
              </Pressable>
            ))}
          </View>
        </Panel>
      </View>
    </View>
  );
}
