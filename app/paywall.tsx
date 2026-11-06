import { useEffect, useRef, useState } from "react";
import { View, Text } from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../src/design/Screen";
import { tokens } from "../src/design/tokens";
import { t } from "../src/i18n";
import { usePlans, type Plan, type PurchaseResult } from "../src/purchases/plans";
import { offeringLabel, type OfferingId } from "../src/purchases/offerings";
import { trackPaywallDeclined, usePaywallShown, usePurchase } from "../src/paywall/usePaywall";
import { PaywallMessage, PlansPending } from "../src/paywall/PlansPending";
import { PlanPicker, defaultPlan } from "../src/paywall/PlanPicker";
import { BuyFooter } from "../src/paywall/BuyFooter";
import { ReviewCard } from "../src/paywall/ReviewCard";
import { IncludedStrip } from "../src/paywall/IncludedStrip";
import { CloseButton } from "../src/paywall/CloseButton";
import { settlePaywall } from "../src/paywall/present";
import { isRedesign } from "../src/design/theme";
import { ConvoStage } from "../src/onboarding/Convo";

/**
 * The paywall every feature gate opens.
 *
 * Add a second vehicle, edit intervals, unlock fuel insights, "Try Pro" in
 * the menu, the win-back screen: each used to await a RevenueCat sheet. They
 * await this screen now, through `src/paywall/present`, and read the answer
 * exactly as before. Purchases here never touch onboarding state; that is
 * the two onboarding screens' job.
 *
 * `offering=discount` draws the introductory weekly plan (the "Try Pro" and
 * win-back paths); anything else draws the default set.
 *
 * Whatever way this screen leaves, the caller hears once. A close, a swipe
 * back, a purchase, and an unmount from a navigation reset all settle the
 * same promise, and `answered` makes the second and later of those no-ops.
 */
export default function PaywallRoute() {
  const router = useRouter();
  const params = useLocalSearchParams<{ offering?: string; source?: string }>();
  const offering: OfferingId = params.offering === "discount" ? "discount" : "default";

  const { plans, loading, retry } = usePlans(offering);
  const [selected, setSelected] = useState<string | null>(null);
  const answered = useRef(false);
  usePaywallShown(offering, plans);

  function settle(result: PurchaseResult) {
    if (answered.current) return;
    answered.current = true;
    settlePaywall(result);
  }

  // A screen popped by a gesture or a reset never ran `onClose`; the caller
  // still has to hear something, or its `await` never returns.
  useEffect(() => () => settle("dismissed"), []);

  const chosen: Plan | null =
    plans?.find((p) => p.id === (selected ?? defaultPlan(plans))) ?? null;

  function leave(result: PurchaseResult) {
    settle(result);
    if (router.canGoBack()) router.back();
  }

  const { busy, msg, purchase, restore } = usePurchase({
    offering,
    restoreSource: `paywall_${params.source ?? "unknown"}`,
    onOwned: () => leave("purchased"),
  });

  function onClose() {
    trackPaywallDeclined(offering);
    leave("dismissed");
  }

  // The plans ride in the footer with the button, under the glass, so the
  // price is on the glass however far the reader scrolls the argument.
  return (
    <Screen
      edges={["top", "bottom"]}
      footer={
        <>
          {plans ? (
            <PlanPicker
              plans={plans}
              selected={chosen?.id ?? defaultPlan(plans)}
              onSelect={setSelected}
              offering={offeringLabel(offering)}
            />
          ) : (
            <PlansPending loading={loading} retry={retry} />
          )}
          <PaywallMessage msg={msg} />
          <BuyFooter plan={chosen} busy={busy} onBuy={() => void purchase(chosen)} onRestore={restore} />
        </>
      }
    >
      <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
        <Text style={{ ...tokens.text.title, color: tokens.color.text }}>{t("paywall.title")}</Text>
        <CloseButton onPress={onClose} disabled={busy} />
      </View>
      {/* Arm A of `app_design`: the car and its line under the title. Plans
          and copy are shared. */}
      {isRedesign() ? <ConvoStage route="paywall" /> : null}

      <IncludedStrip />
      <ReviewCard />
    </Screen>
  );
}
