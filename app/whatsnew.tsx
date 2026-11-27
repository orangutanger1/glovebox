import { useEffect, useState } from "react";
import { View, Text } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../src/design/Screen";
import { Button } from "../src/design/Button";
import { Panel } from "../src/design/Surface";
import { tokens } from "../src/design/tokens";
import { formatDate, t } from "../src/i18n";
import { getRelease, getUnseenItems, markReleaseSeen, releaseHistory } from "../src/whatsnew";
import type { Release } from "../src/whatsnew/state";
import { requestReviewAfterWhatsNew } from "../src/review";
import { track } from "../src/analytics";

/**
 * "What's new" after a major release, then Apple's review prompt ("Enjoying
 * Wrenchy?") over the garage.
 *
 * Reached only from the launch guard, on the first launch that carries a
 * release this install has not seen (see `dueRelease`). It never interrupts
 * someone mid-task: it is the first thing on the launch, after news, and only
 * people who still open the app after an update ever get here.
 *
 * Settings also opens it (`from=settings`) as the update log: every release
 * this look was shown, newest first, each under the day it shipped. That visit
 * goes back to Settings and never asks for a rating: the user came to read,
 * not to be asked.
 */
export default function WhatsNew() {
  const router = useRouter();
  const { release: id, from } = useLocalSearchParams<{ release?: string; from?: string }>();
  const release = getRelease(id);
  const fromSettings = from === "settings";
  // From launch, everything this install missed (read once, before the
  // release is marked seen). From Settings, the whole log instead.
  const [log] = useState<readonly Release[]>(() => (fromSettings ? releaseHistory() : []));
  const [items] = useState<readonly string[]>(() => {
    if (!release || fromSettings) return [];
    try {
      const unseen = getUnseenItems();
      return unseen.length > 0 ? unseen : release.items;
    } catch {
      return release.items;
    }
  });

  useEffect(() => {
    if (!release) {
      if (fromSettings) router.back();
      else router.replace("/");
      return;
    }
    markReleaseSeen(release.id);
    track("whats_new_shown", { release: release.id, source: fromSettings ? "settings" : "launch" });
  }, []);

  if (!release) return null;

  function onContinue() {
    if (!release) return;
    if (fromSettings) {
      track("whats_new_closed", { release: release.id, source: "settings" });
      router.back();
      return;
    }
    track("whats_new_closed", { release: release.id, source: "launch" });
    router.replace("/");
    // Apple's "Enjoying Wrenchy?" sheet, over the garage once it has settled.
    requestReviewAfterWhatsNew(release.id);
  }

  return (
    <Screen
      // Registered with `headerShown: false`, like the win-back: the top inset
      // is this screen's to claim.
      edges={["top", "bottom"]}
      title={t("whatsnew.title")}
      footer={<Button label={t("whatsnew.cta")} onPress={onContinue} />}
    >
      {fromSettings ? (
        log.map((r) => (
          <View key={r.id} style={{ gap: tokens.space.sm }}>
            <Text style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{shippedOn(r)}</Text>
            <Items items={r.items} />
          </View>
        ))
      ) : (
        <>
          <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
            {t("whatsnew.subtitle")}
          </Text>
          <Items items={items} />
        </>
      )}
    </Screen>
  );
}

/** The day a release reached users, as its calendar day everywhere: `since`
 *  is UTC midnight, which is the evening before west of Greenwich. */
function shippedOn(r: Release): string {
  return formatDate(`${r.since.slice(0, 10)}T12:00:00`);
}

function Items({ items }: { items: readonly string[] }) {
  return (
    <Panel>
      <View style={{ padding: tokens.space.md, gap: tokens.space.lg }}>
        {items.map((item) => (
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
  );
}
