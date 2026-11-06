import { useState } from "react";
import { View, Text } from "react-native";
import { tokens } from "../../src/design/tokens";
import { Check } from "../../src/design/Check";
import { formatDate, t } from "../../src/i18n";
import { nextUp, type Plan as MaintenancePlan } from "../../src/onboarding/plan";
import { usePlans, type Plan } from "../../src/purchases/plans";
import { trackPaywallDeclined, usePaywallShown, usePurchase } from "../../src/paywall/usePaywall";
import { PaywallMessage, PlansPending } from "../../src/paywall/PlansPending";
import { PlanPicker, defaultPlan } from "../../src/paywall/PlanPicker";
import { BuyFooter } from "../../src/paywall/BuyFooter";
import { ReviewCard } from "../../src/paywall/ReviewCard";
import { IncludedStrip } from "../../src/paywall/IncludedStrip";
import { CloseButton } from "../../src/paywall/CloseButton";
import { OnboardingScreen } from "../../src/onboarding/Screen";
import { isRedesign } from "../../src/design/theme";
import { Journey } from "../../src/paywall/Journey";
import type { IconName } from "../../src/redesign/icons";
import { useOnboardingFindings } from "../../src/onboarding/usePlan";
import { tNamed } from "../../src/onboarding";
import { useAdvance, useFinish } from "../../src/onboarding/nav";

/**
 * The first ask, with the price on it.
 *
 * Until 2026-09-16 this screen was the argument and a RevenueCat sheet was
 * the price list, a tap and a median 3.5 seconds away. On the first day with
 * paid traffic 59 people saw that sheet and none bought; 35 more never opened
 * the one after it. The list is drawn here now, under the argument, in the
 * app's own material, so the reader who has just been shown their car's
 * overdue count sees what it costs to fix that without leaving the page.
 *
 * Top to bottom: the promise, three rows that evidence it against this car
 * (see `BenefitPoints`), what the subscription includes, the one review the app has. The plans and
 * the button are in the footer, pinned under the scroll, so the price list
 * is on the glass from the first frame to the last however far the argument
 * above it runs; a plan that scrolls away with the review is a plan the
 * reader has to go and find again once they have decided.
 *
 * The close is the decline the sheet's close button used to be, and it goes
 * where "Not now" went: to the trial, which is the whole reason the trial
 * exists. It arrives late (see `CloseButton`). There is still no free door.
 */

/** How long the screen has no exit drawn on it. */
const CLOSE_AFTER_MS = 4000;
export default function OnboardingPaywall() {
  const advance = useAdvance("paywall");
  const finish = useFinish();
  const { vehicleName, plan } = useOnboardingFindings();
  const { plans, loading, retry } = usePlans("default");
  const [selected, setSelected] = useState<string | null>(null);
  usePaywallShown("default", plans);

  const chosen: Plan | null =
    plans?.find((p) => p.id === (selected ?? defaultPlan(plans))) ?? null;

  const { busy, msg, purchase, restore } = usePurchase({
    offering: "default",
    restoreSource: "onboarding_paywall",
    onOwned: finish,
  });

  function onClose() {
    trackPaywallDeclined("default");
    advance();
  }

  return (
    <OnboardingScreen
      route="paywall"
      // Arm A of `app_design` draws the same screen as Opal's: the car's line,
      // the benefits as a journey, and the plans on a sheet. Plans, prices,
      // timer, copy and events are shared between arms.
      footerSheet
      title={tNamed("offer.paywall.title")}
      subtitle={t("offer.paywall.subtitle")}
      trailing={<CloseButton onPress={onClose} disabled={busy} delayMs={CLOSE_AFTER_MS} />}
      footer={
        <>
          {plans ? (
            <PlanPicker
              plans={plans}
              selected={chosen?.id ?? defaultPlan(plans)}
              onSelect={setSelected}
              layout="rows"
              offering="current"
            />
          ) : (
            <PlansPending loading={loading} retry={retry} />
          )}
          <PaywallMessage msg={msg} />
          <BuyFooter plan={chosen} busy={busy} onBuy={() => void purchase(chosen)} onRestore={restore} />
        </>
      }
    >
      <BenefitPoints plan={plan} vehicleName={vehicleName} />

      <IncludedStrip />

      <ReviewCard />
    </OnboardingScreen>
  );
}

/**
 * Three rows that evidence the promise against this car. From 2026-09-24 to
 * 09-30 they were the `points` arm of `paywall_preview` and beat a preview of
 * the car's plan (`src/paywall/PlanPreview`, kept but unused) on buy taps.
 *
 * The middle row is the overdue count when there is one. When there is not,
 * which on a fresh install is always, it is the history benefit instead:
 * "nothing overdue today" was true only because nothing had been logged,
 * and a paywall congratulating an empty record is not evidence of anything.
 */
function BenefitPoints({ plan, vehicleName }: { plan: MaintenancePlan; vehicleName: string }) {
  const next = nextUp(plan);
  const middle =
    plan.pastDue > 0
      ? {
          title: t("offer.paywall.point.due.title", { count: plan.pastDue }),
          subtitle: next?.dueAt
            ? t("offer.paywall.point.due.subtitle", { date: formatDate(next.dueAt) })
            : t("offer.paywall.point.due.noNext"),
        }
      : {
          title: t("offer.paywall.point.history.title"),
          subtitle: t("offer.paywall.point.history.subtitle"),
        };

  const points: { icon: IconName; title: string; subtitle: string }[] = [
    {
      icon: "calendar",
      title: t("offer.paywall.point.tracked.title", { vehicle: vehicleName }),
      subtitle: t("offer.paywall.point.tracked.subtitle", { count: plan.items.length }),
    },
    { icon: plan.pastDue > 0 ? "gauge" : "receipt", ...middle },
    {
      icon: "bell",
      title: t("offer.paywall.point.reminders.title"),
      subtitle: t("offer.paywall.point.reminders.subtitle"),
    },
  ];

  if (isRedesign()) return <Journey points={points} />;

  return (
    <View style={{ gap: tokens.space.sm + 2 }}>
      {points.map((point) => (
        <View key={point.title} style={{ flexDirection: "row", alignItems: "flex-start", gap: tokens.space.sm }}>
          <View style={{ paddingTop: 1 }}>
            <Check size={14} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={{ ...tokens.text.body, fontWeight: "600", color: tokens.color.text }}>{point.title}</Text>
            <Text style={{ ...tokens.text.caption, color: tokens.color.textMuted }}>{point.subtitle}</Text>
          </View>
        </View>
      ))}
    </View>
  );
}
