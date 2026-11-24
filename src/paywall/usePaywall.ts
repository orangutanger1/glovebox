import { useEffect, useRef, useState } from "react";
import * as Haptics from "expo-haptics";
import { track } from "../analytics";
import { t } from "../i18n";
import { notePurchase } from "../review";
import { presentRedeemSheet, restore, whenProArrives } from "../purchases";
import { buy, usePlans, type Plan, type PurchaseResult } from "../purchases/plans";
import { defaultPlan } from "./PlanPicker";
import { offeringLabel, type OfferingId } from "../purchases/offerings";

/**
 * An offering's plans and the one the reader has picked, which is the
 * default plan until they tap another.
 */
export function usePaywallPlans(offering: OfferingId) {
  const { plans, loading, retry } = usePlans(offering);
  const [selected, setSelected] = useState<string | null>(null);
  const chosen: Plan | null = !plans
    ? null
    : selected === null
      ? defaultPlan(plans)
      : (plans.find((p) => p.id === selected) ?? null);
  return { plans, chosen, select: setSelected, loading, retry };
}

/**
 * The funnel's `paywall_shown → paywall_presented` step, in the sheet's
 * vocabulary: shown once per mount, presented once the prices are drawn, with
 * how long that took. `plans` is the list the screen actually draws.
 */
export function usePaywallShown(offering: OfferingId, plans: Plan[] | null): void {
  const label = offeringLabel(offering);
  const mounted = useRef(Date.now());
  useEffect(() => {
    track("paywall_shown", { offering: label });
  }, [label]);
  useEffect(() => {
    if (plans) track("paywall_presented", { offering: label, ms: Date.now() - mounted.current });
  }, [plans, label]);
}

/** The screen's own close, the decline the sheet's close button used to be.
 *  Purchases and cancelled sheets report `paywall_closed` from `buy`. */
export function trackPaywallDeclined(offering: OfferingId): void {
  track("paywall_closed", { offering: offeringLabel(offering), outcome: "dismissed", result: "DECLINED" });
}

/**
 * Buying and restoring, shared by every paywall screen: one action at a time,
 * the store's error under the button, and `onOwned` once the customer holds
 * the entitlement — `"paid"` after a sale, `"restored"` after a restore,
 * `"redeemed"` after an offer code. `restoreSource` names the screen on
 * `restore_attempted` and the code events.
 */
export function usePurchase(opts: {
  offering: OfferingId;
  restoreSource: string;
  onOwned: (how: "paid" | "restored" | "redeemed") => void;
}) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  // Apple's code sheet never says whether a code went through; the
  // entitlement arriving does. The listener is attached only once the sheet
  // has been opened from this screen, so a renewal landing while someone reads
  // the paywall is not booked as a redemption; it fires `onOwned` once and is
  // dropped on unmount.
  const detachCode = useRef<(() => void) | null>(null);
  const onOwnedRef = useRef(opts.onOwned);
  onOwnedRef.current = opts.onOwned;
  useEffect(() => () => detachCode.current?.(), []);

  async function redeem(): Promise<void> {
    if (busy) return;
    setMsg(null);
    try {
      const shown = await presentRedeemSheet();
      track("code_redeem_opened", { source: opts.restoreSource, shown });
      if (!shown) {
        setMsg(t("settings.store.error"));
        return;
      }
      if (detachCode.current) return;
      const source = opts.restoreSource;
      detachCode.current = whenProArrives(() => {
        track("code_redeemed", { source });
        notePurchase();
        onOwnedRef.current("redeemed");
      });
    } catch {
      track("code_redeem_opened", { source: opts.restoreSource, shown: false });
      setMsg(t("settings.store.error"));
    }
  }

  async function purchase(plan: Plan | null): Promise<PurchaseResult | null> {
    if (busy || !plan) return null;
    setBusy(true);
    setMsg(null);
    try {
      const outcome = await buy(plan, opts.offering);
      if (outcome === "purchased") {
        // The receipt, felt: the same success the log gives a saved service,
        // for the one tap in the app that cost money.
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
        opts.onOwned("paid");
      } else if (outcome === "unavailable") {
        setMsg(t("settings.store.error"));
      }
      return outcome;
    } finally {
      setBusy(false);
    }
  }

  async function restoreOwned(): Promise<void> {
    if (busy) return;
    setBusy(true);
    setMsg(null);
    try {
      const found = await restore();
      track("restore_attempted", { source: opts.restoreSource, found });
      if (found) {
        opts.onOwned("restored");
        return;
      }
      setMsg(t("settings.restore.none"));
    } catch {
      track("restore_attempted", { source: opts.restoreSource, found: null });
      setMsg(t("settings.store.error"));
    } finally {
      setBusy(false);
    }
  }

  return { busy, msg, purchase, restore: restoreOwned, redeem };
}
