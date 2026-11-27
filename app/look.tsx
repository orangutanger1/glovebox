import { useEffect, useRef, type ReactNode } from "react";
import { Alert, DevSettings, Pressable, Text, View } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import * as Updates from "expo-updates";
import { Screen } from "../src/design/Screen";
import { tokens } from "../src/design/tokens";
import { isRedesign, setThemeOverride, type Theme } from "../src/design/theme";
import { markLookAsked, markLookSwitched } from "../src/design/lookPrompt";
import { Mascot } from "../src/mascot/Mascot";
import { isPro } from "../src/purchases";
import { track } from "../src/analytics";
import { t } from "../src/i18n";

/** Mascot's page colour, so its preview tile shows the look as it is. */
const MASCOT_PAGE = "#F6F3EE";
/** Classic's page and card, for the same reason. */
const CLASSIC_PAGE = "#0A0B0D";
const CLASSIC_CARD = "#131518";

/**
 * The one-time look choice, after `app_design` ended (see
 * `src/design/lookPrompt.ts` for who is sent here).
 *
 * Both looks are buttons, and the current one is one of them, so keeping it is
 * a choice like the other and there is no close without choosing. Either way
 * the choice is stored as the override, so the look stays what the user said.
 * Only a change reloads: the look is read in styles across the tree.
 *
 * Settings opens the same screen (`from=settings`) so the look can be changed
 * with both previews in view. That visit has a Cancel, goes back to Settings,
 * and is logged as a Settings change, not as an answer to the launch prompt.
 */
export default function Look() {
  const router = useRouter();
  const current: Theme = isRedesign() ? "redesign" : "classic";
  const pro = useRef<boolean | null>(null);
  const fromSettings = useLocalSearchParams<{ from?: string }>().from === "settings";

  useEffect(() => {
    markLookAsked();
    if (fromSettings) return;
    isPro()
      .catch(() => null)
      .then((p) => {
        pro.current = p;
        track("look_prompt_shown", { current, pro: p });
      });
  }, []);

  function leave() {
    if (fromSettings) router.back();
    else router.replace("/");
  }

  function choose(to: Theme) {
    if (!fromSettings) track("look_prompt_answered", { current, chosen: to, pro: pro.current });
    if (to === current) {
      // The launch prompt stores a kept look too, so the choice sticks; from
      // Settings nothing changed and nothing is written.
      if (!fromSettings) setThemeOverride(to);
      leave();
      return;
    }
    setThemeOverride(to);
    track("theme_changed", { from: current, to, source: fromSettings ? "settings" : "prompt" });
    markLookSwitched();
    Updates.reloadAsync().catch(() => {
      try {
        DevSettings.reload();
      } catch {
        // No reload available: say so rather than carry on in half the look.
        leave();
        Alert.alert(t("settings.theme.restart"));
      }
    });
  }

  return (
    <Screen
      title={t(fromSettings ? "settings.theme.title" : "settings.look.title")}
      edges={["top", "bottom"]}
      footer={
        fromSettings ? (
          <Pressable onPress={() => router.back()} accessibilityRole="button" accessibilityLabel={t("settings.theme.cancel")} hitSlop={8}>
            {({ pressed }) => (
              <Text style={{ ...tokens.text.body, fontWeight: "600", textAlign: "center", color: pressed ? tokens.color.text : tokens.color.textMuted, paddingVertical: tokens.space.sm }}>
                {t("settings.theme.cancel")}
              </Text>
            )}
          </Pressable>
        ) : undefined
      }
    >
      <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
        {t(fromSettings ? "settings.theme.body" : "settings.look.body")}
      </Text>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.md }}>
        <Option
          label={t("settings.theme.mascot")}
          caption={t("settings.look.mascot.caption")}
          current={current === "redesign"}
          onPress={() => choose("redesign")}
          preview={
            <View style={{ backgroundColor: MASCOT_PAGE, alignItems: "center", justifyContent: "center", height: 150 }}>
              <Mascot mood="happy" size={110} />
            </View>
          }
        />
        <Option
          label={t("settings.theme.classic")}
          caption={t("settings.look.classic.caption")}
          current={current === "classic"}
          onPress={() => choose("classic")}
          preview={
            <View style={{ backgroundColor: CLASSIC_PAGE, justifyContent: "center", height: 150, padding: 14, gap: 8 }}>
              <View style={{ backgroundColor: CLASSIC_CARD, borderRadius: 12, padding: 12, gap: 6 }}>
                <View style={{ height: 8, width: "60%", borderRadius: 4, backgroundColor: "#E8EAED" }} />
                <View style={{ height: 6, width: "40%", borderRadius: 3, backgroundColor: "#5C636E" }} />
              </View>
              <View style={{ backgroundColor: CLASSIC_CARD, borderRadius: 12, padding: 12, gap: 6 }}>
                <View style={{ height: 8, width: "50%", borderRadius: 4, backgroundColor: "#E8EAED" }} />
                <View style={{ height: 6, width: "70%", borderRadius: 3, backgroundColor: "#5C636E" }} />
              </View>
            </View>
          }
        />
      </View>
    </Screen>
  );
}

function Option({
  label,
  caption,
  current,
  preview,
  onPress,
}: {
  label: string;
  caption: string;
  current: boolean;
  preview: ReactNode;
  onPress: () => void;
}) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ selected: current }}
      style={({ pressed }) => ({
        flexGrow: 1,
        flexBasis: 150,
        borderRadius: tokens.radius.md,
        borderWidth: current ? 2 : 1,
        borderColor: current ? tokens.color.text : tokens.color.hairline,
        overflow: "hidden",
        opacity: pressed ? 0.85 : 1,
        backgroundColor: tokens.color.surface,
      })}
    >
      {preview}
      <View style={{ padding: tokens.space.md, gap: 2 }}>
        <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: tokens.space.sm }}>
          <Text style={{ ...tokens.text.heading, color: tokens.color.text }}>{label}</Text>
          {current ? (
            <Text style={{ ...tokens.text.legend, color: tokens.color.textMuted }}>{t("settings.look.current")}</Text>
          ) : null}
        </View>
        <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>{caption}</Text>
      </View>
    </Pressable>
  );
}
