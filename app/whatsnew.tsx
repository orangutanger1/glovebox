import { useEffect } from "react";
import { View, Text } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../src/design/Screen";
import { Button } from "../src/design/Button";
import { Panel } from "../src/design/Surface";
import { tokens } from "../src/design/tokens";
import { t } from "../src/i18n";
import { getRelease, markReleaseSeen } from "../src/whatsnew";
import { rateScreenDue } from "../src/review";
import { rateHref } from "../src/routes";
import { track } from "../src/analytics";

/**
 * "What's new" after a major release, then the rate screen.
 *
 * Reached only from the launch guard, on the first launch that carries a
 * release this install has not seen (see `dueRelease`). It never interrupts
 * someone mid-task: it is the first thing on the launch, after news, and only
 * people who still open the app after an update ever get here.
 */
export default function WhatsNew() {
  const router = useRouter();
  const { release: id } = useLocalSearchParams<{ release?: string }>();
  const release = getRelease(id);

  useEffect(() => {
    if (!release) {
      router.replace("/");
      return;
    }
    markReleaseSeen(release.id);
    track("whats_new_shown", { release: release.id });
  }, []);

  if (!release) return null;

  function onContinue() {
    if (!release) return;
    const rate = rateScreenDue();
    track("whats_new_closed", { release: release.id, rate_screen: rate });
    if (rate) router.replace(rateHref(release.id));
    else router.replace("/");
  }

  return (
    <Screen
      // Registered with `headerShown: false`, like the win-back: the top inset
      // is this screen's to claim.
      edges={["top", "bottom"]}
      title={t("whatsnew.title")}
      footer={<Button label={t("whatsnew.cta")} onPress={onContinue} />}
    >
      <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
        {t("whatsnew.subtitle")}
      </Text>
      <Panel>
        <View style={{ padding: tokens.space.md, gap: tokens.space.lg }}>
          {release.items.map((item) => (
            <View key={item} style={{ gap: tokens.space.xs }}>
              <Text style={{ ...tokens.text.body, color: tokens.color.text, fontWeight: "600" }}>
                {t(`whatsnew.${item}.title`)}
              </Text>
              <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>
                {t(`whatsnew.${item}.body`)}
              </Text>
            </View>
          ))}
        </View>
      </Panel>
    </Screen>
  );
}
