import { useEffect, useState } from "react";
import { View, Text, Pressable } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../src/design/Screen";
import { Button } from "../src/design/Button";
import { isRedesign } from "../src/design/theme";
import { tokens } from "../src/design/tokens";
import { Mascot } from "../src/mascot/Mascot";
import { formatNumber, t } from "../src/i18n";
import { rateFromScreen, openWriteReview } from "../src/review";
import { fetchStoreRating } from "../src/review/proof";
import { openFeedback } from "../src/feedback";
import { markRateTapped } from "../src/whatsnew";
import { showsProof } from "../src/whatsnew/state";
import { track } from "../src/analytics";

/**
 * The ask that follows "What's new", unless this install tapped Rate in the
 * last year.
 *
 * Everyone sees the same Rate button; "Send feedback" sits under it, never in
 * place of it, so nobody is routed away from the store by what they might
 * say (that would be review gating). After a rating the button becomes "Write
 * a review" for anyone who wants to say more, and closing is always one tap.
 *
 * The rating line is Apple's live figure for the user's storefront, shown
 * only once there are enough ratings to mean something (`showsProof`).
 */
export default function Rate() {
  const router = useRouter();
  const { release = "" } = useLocalSearchParams<{ release?: string }>();
  const [rated, setRated] = useState(false);
  const [busy, setBusy] = useState(false);
  const [rating, setRating] = useState<{ average: number; count: number } | null>(null);
  const redesign = isRedesign();

  useEffect(() => {
    let live = true;
    track("rate_screen_shown", { release });
    void fetchStoreRating().then((r) => {
      if (!live || !showsProof(r)) return;
      setRating(r);
      track("rate_screen_proof", { release, count: r!.count });
    });
    return () => {
      live = false;
    };
  }, []);

  async function onRate() {
    if (busy) return;
    setBusy(true);
    // Stamped before StoreKit is asked: the choice to rate is what the
    // cooldown counts, whatever iOS then draws.
    markRateTapped();
    const via = await rateFromScreen(release);
    track("rate_screen_action", { release, action: "rate", via });
    setRated(true);
    setBusy(false);
  }

  function onWrite() {
    track("rate_screen_action", { release, action: "write" });
    void openWriteReview();
  }

  function onClose() {
    track("rate_screen_action", { release, action: rated ? "done" : "close" });
    router.replace("/");
  }

  return (
    <Screen
      edges={["top", "bottom"]}
      title={t("whatsnew.rate.title")}
      footer={
        <>
          <Button
            label={rated ? t("whatsnew.rate.write") : t("whatsnew.rate.cta")}
            onPress={rated ? onWrite : onRate}
            disabled={busy}
          />
          <Pressable
            onPress={() => {
              track("feedback_opened", { source: "rate" });
              void openFeedback();
            }}
            style={{ alignItems: "center", paddingVertical: tokens.space.sm }}
          >
            <Text style={{ ...tokens.text.legend, color: tokens.color.textMuted }}>
              {t("whatsnew.rate.feedback")}
            </Text>
          </Pressable>
          <Pressable
            onPress={onClose}
            disabled={busy}
            style={{ alignItems: "center", paddingVertical: tokens.space.sm }}
          >
            <Text style={{ ...tokens.text.legend, color: tokens.color.textMuted }}>
              {rated ? t("whatsnew.rate.done") : t("whatsnew.rate.close")}
            </Text>
          </Pressable>
        </>
      }
    >
      {redesign ? (
        <View style={{ alignItems: "center", paddingVertical: tokens.space.md }}>
          <Mascot mood={rated ? "celebrating" : "happy"} size={120} animate />
        </View>
      ) : null}

      <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
        {rated ? t("whatsnew.rate.thanks") : t("whatsnew.rate.body")}
      </Text>

      {rating ? (
        <Text style={{ ...tokens.text.body, color: tokens.color.text }}>
          {t("whatsnew.rate.proof", {
            rating: formatNumber(Math.round(rating.average * 10) / 10),
            count: rating.count,
          })}
        </Text>
      ) : null}
    </Screen>
  );
}
