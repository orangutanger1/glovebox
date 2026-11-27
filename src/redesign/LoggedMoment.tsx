import { useEffect, useRef } from "react";
import { AccessibilityInfo, Animated, Easing, Modal, Pressable, Text, View, findNodeHandle } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { tokens } from "../design/tokens";
import { v2 } from "../design/type";
import { useReduceMotion } from "../design/useReduceMotion";
import { t, formatNumber, formatShortDate } from "../i18n";
import { distanceUnitLabel } from "../units/format";
import { serviceName } from "../schedule/names";
import { Mascot } from "../mascot/Mascot";
import { isRedesign } from "../design/theme";

const EASE = Easing.bezier(...tokens.motion.easeOut);

/**
 * A v2's "logged" moment, in place of arm A's toast: a full-colour screen with
 * the celebrating car, "Oil Change logged." and when it is next due. It stays
 * until Done; logging is the one thing the app exists for, and it earns a
 * screen of its own.
 *
 * The car is the still (the loops have the page colour baked in) and pops in
 * through `Mascot`'s own mood pop; it never hops. No haptic: the log form
 * already fires the success one on save.
 *
 * Classic gets the same moment in its own look (since 2026-11-26, when Classic
 * took Mascot's features): the dark page, a green check in place of the car,
 * the system face, the same Done.
 */
export function LoggedMoment({
  service,
  next,
  visible,
  onDone,
}: {
  /** The service type as logged (not its display name). */
  service: string;
  next: { dueOdometer?: number; dueAt?: string } | null;
  visible: boolean;
  onDone: () => void;
}) {
  const insets = useSafeAreaInsets();
  const reduced = useReduceMotion();
  const fade = useRef(new Animated.Value(0)).current;
  const rise = useRef(new Animated.Value(reduced ? 0 : 12)).current;
  const title = useRef<Text>(null);

  useEffect(() => {
    if (!visible) return;
    fade.setValue(0);
    rise.setValue(reduced ? 0 : 12);
    const run = Animated.parallel([
      Animated.timing(fade, { toValue: 1, duration: tokens.motion.base, easing: EASE, useNativeDriver: true }),
      Animated.timing(rise, { toValue: 0, duration: tokens.motion.base, easing: EASE, useNativeDriver: true }),
    ]);
    run.start();
    const node = title.current ? findNodeHandle(title.current) : null;
    if (node) AccessibilityInfo.setAccessibilityFocus(node);
    return () => run.stop();
  }, [visible, reduced, fade, rise]);

  if (!visible) return null;

  const line = next
    ? next.dueOdometer !== undefined
      ? t("redesign.logged.nextAt", { reading: `${formatNumber(next.dueOdometer)} ${distanceUnitLabel()}` })
      : next.dueAt
        ? t("redesign.logged.nextBy", { date: formatShortDate(next.dueAt) })
        : null
    : null;
  const upper = v2.label().textTransform === "uppercase";
  const classic = !isRedesign();
  const page = classic ? tokens.color.housing : tokens.redesign.accentDeep;
  const ink = classic ? tokens.color.text : tokens.color.onAccent;

  return (
    <Modal transparent animationType="none" statusBarTranslucent visible onRequestClose={onDone}>
      <Animated.View style={{ flex: 1, backgroundColor: page, opacity: fade }}>
        <Animated.View
          style={{
            flex: 1,
            alignItems: "center",
            justifyContent: "center",
            paddingHorizontal: tokens.space.lg,
            gap: tokens.space.md,
            transform: [{ translateY: rise }],
          }}
        >
          {classic ? (
            <View
              accessibilityElementsHidden
              importantForAccessibility="no"
              style={{
                width: 96,
                height: 96,
                borderRadius: 48,
                backgroundColor: tokens.color.green,
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Text style={{ fontSize: 44, fontWeight: "700", color: tokens.color.housing }}>{"✓"}</Text>
            </View>
          ) : (
            <Mascot mood="celebrating" size={200} />
          )}
          <Text
            ref={title}
            accessibilityRole="header"
            style={{ ...(classic ? tokens.text.title : v2.greeting()), color: ink, textAlign: "center" }}
          >
            {t("redesign.logged.title", { service: serviceName(service) })}
          </Text>
          {line ? (
            <Text
              style={{
                ...(classic ? tokens.text.body : v2.value()),
                fontSize: 15,
                // Plain white: 85% white is 4.2:1 on this blue at 15 pt.
                color: classic ? tokens.color.textMuted : "#FFFFFF",
                textAlign: "center",
                ...(upper && !classic ? { textTransform: "uppercase" as const, letterSpacing: 1.2 } : {}),
              }}
            >
              {line}
            </Text>
          ) : null}
        </Animated.View>
        <View style={{ paddingHorizontal: tokens.space.lg, paddingBottom: insets.bottom + tokens.space.lg }}>
          <Pressable
            onPress={onDone}
            accessibilityRole="button"
            style={({ pressed }) => ({
              height: 52,
              borderRadius: 26,
              backgroundColor: "#FFFFFF",
              alignItems: "center",
              justifyContent: "center",
              opacity: pressed ? 0.85 : 1,
            })}
          >
            <Text style={{ ...tokens.text.body, fontWeight: "600", color: classic ? tokens.color.housing : tokens.redesign.ink }}>{t("redesign.logged.done")}</Text>
          </Pressable>
        </View>
      </Animated.View>
    </Modal>
  );
}
