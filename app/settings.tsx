import { Chevron } from "../src/design/Chevron";
import { useCallback, useRef, useState } from "react";
import { Alert, AppState, Linking, Text, View } from "react-native";
import { useFocusEffect, useRouter } from "expo-router";
import { Screen } from "../src/design/Screen";
import { Card } from "../src/design/Card";
import { Panel } from "../src/design/Surface";
import { ListRow } from "../src/design/ListRow";
import { tokens } from "../src/design/tokens";
import { t, formatShortDate, getLanguage } from "../src/i18n";
import { LANGUAGE_NAMES } from "../src/i18n/names";
import {
  changeDistanceUnit,
  convertDistance,
  getDistanceUnit,
  type DistanceUnit,
} from "../src/units";
import { distanceUnitLabel, formatDistance } from "../src/units/format";
import { exportAndShare } from "../src/export/share";
import { restore, presentPaywall, presentCustomerCenter } from "../src/purchases";
import { useIsPro } from "../src/purchases/useIsPro";
import {
  canAskPermission,
  requestPermission,
  rescheduleAll,
  reminderStatus,
  type ReminderStatus,
} from "../src/notify";
import { resetOnboarding } from "../src/onboarding";
import { track, trackNotificationPermission } from "../src/analytics";
import { isRedesign } from "../src/design/theme";
import { latestRelease } from "../src/whatsnew";
import { LOOK_FROM_SETTINGS_HREF, whatsNewHref } from "../src/routes";

export default function Settings() {
  const router = useRouter();
  const [msg, setMsg] = useState("");
  const pro = useIsPro();
  const [reminders, setReminders] = useState<ReminderStatus | null>(null);

  // What iOS last said. Only used to notice the transition into "granted",
  // which is the moment there is repair work to do.
  const lastPermission = useRef<ReminderStatus["permission"] | null>(null);

  /**
   * Re-reads iOS, and rebuilds the schedule if permission has just appeared.
   *
   * The rebuild is the half that was missing. Permission granted outside the
   * app arms nothing on its own: `rescheduleAll` is what turns records into
   * pending notifications, and it is a no-op while permission is absent — so
   * the launch that ran it last ran it before the user said yes. Without this,
   * the row went from "Turn on reminders" straight to "No reminders scheduled",
   * which reads as the button having failed.
   *
   * Gated on the transition rather than on `count === 0`, because zero is a
   * truthful answer for a car whose services all carry mileage-only intervals,
   * and rebuilding the whole queue on every foreground to re-derive it is work
   * for nothing.
   */
  const readReminders = useCallback(async (): Promise<ReminderStatus> => {
    let status = await reminderStatus();
    if (status.permission === "granted" && lastPermission.current !== "granted") {
      await rescheduleAll();
      status = await reminderStatus();
    }
    lastPermission.current = status.permission;
    return status;
  }, []);

  // Re-read on every focus *and* on every return to the foreground.
  //
  // Focus alone was not enough, and the gap was the whole bug: tapping the row
  // while iOS holds a hard denial sends the user to Settings.app, and while
  // they are there this screen is backgrounded but never blurred — expo-router
  // does not change focus for an app switch. So the user flipped the toggle in
  // iOS Settings, came back, and read "Reminders are blocked" about a system
  // that had just agreed. `AppState` is the only event that fires on that
  // return.
  useFocusEffect(
    useCallback(() => {
      let live = true;
      const read = () => {
        readReminders()
          .then((s) => live && setReminders(s))
          .catch(() => live && setReminders(null));
      };
      read();
      const sub = AppState.addEventListener("change", (next) => {
        if (next === "active") read();
      });
      return () => {
        live = false;
        sub.remove();
      };
    }, [readReminders])
  );

  async function refreshReminders() {
    try {
      setReminders(await readReminders());
    } catch {
      setReminders(null);
    }
  }

  // Every one of these calls out to the OS or to RevenueCat and can reject.
  // An unhandled rejection here left the user tapping a button that did
  // nothing and said nothing.
  async function onExport() {
    try {
      await exportAndShare();
      track("data_exported", { outcome: "shared" });
    } catch {
      track("data_exported", { outcome: "failed" });
      setMsg(t("settings.export.error"));
    }
  }

  // Granting permission is only half of turning reminders on. Onboarding
  // rebuilt the schedule afterwards and this screen did not, so enabling
  // reminders here armed precisely nothing until the next cold start.
  async function onReminders() {
    track("settings_action", { action: "reminders", permission: reminders?.permission ?? null });
    if (reminders?.permission === "denied") {
      // Nothing else can be done in-app: once iOS has a hard denial recorded,
      // requestPermissionsAsync returns denied without ever prompting again.
      trackNotificationPermission("denied", { source: "settings", prompted: false });
      Linking.openSettings().catch(() => setMsg(t("settings.reminders.openSettings")));
      return;
    }

    // One event per tap, as in onboarding: a failed reschedule after the
    // answer is known is not an `unavailable`.
    let reported = false;
    try {
      let isGranted = reminders?.permission === "granted";
      if (isGranted) {
        trackNotificationPermission("granted", { source: "settings", prompted: false });
      } else {
        // `reminders` can be null when its read failed, so whether a dialog
        // will appear is asked of iOS rather than inferred from it.
        const prompted = await canAskPermission();
        isGranted = await requestPermission();
        trackNotificationPermission(isGranted ? "granted" : "denied", { source: "settings", prompted });
      }
      reported = true;
      if (isGranted) {
        await rescheduleAll();
        await refreshReminders();
        setMsg(t("settings.reminders.scheduled"));
      } else {
        await refreshReminders();
        setMsg(t("settings.reminders.denied"));
      }
    } catch {
      if (!reported) trackNotificationPermission("unavailable", { source: "settings" });
      setMsg(t("settings.reminders.error"));
    }
  }

  // The next date is a second whole message rather than a suffix on the first:
  // where it lands in the sentence is the translator's decision, not ours.
  function reminderLabel(): string {
    if (!reminders || reminders.permission === "undetermined") return t("settings.reminders.enable");
    if (reminders.permission === "denied") return t("settings.reminders.blocked");
    if (reminders.count === 0) return t("settings.reminders.none");
    if (reminders.nextAt) {
      return t("settings.reminders.onNext", {
        count: reminders.count,
        date: formatShortDate(reminders.nextAt),
      });
    }
    return t("settings.reminders.on", { count: reminders.count });
  }

  // Gated before the screen, the same way Add vehicle is: showing someone a
  // full interval editor and only refusing at Save is the version of this that
  // wastes their time.
  async function onIntervals() {
    track("settings_action", { action: "intervals" });
    try {
      if (!(await presentPaywall("settings_intervals"))) return;
    } catch {
      setMsg(t("settings.store.error"));
      return;
    }
    router.push("/intervals");
  }

  async function onUpgrade() {
    track("settings_action", { action: "upgrade" });
    try {
      if (await presentPaywall("settings_upgrade")) {
        setMsg(t("settings.pro.on"));
      }
    } catch {
      setMsg(t("settings.store.error"));
    }
  }

  /**
   * Cancelling, switching between monthly and annual, and asking for a refund
   * all live in here. The entitlement listener behind useIsPro picks up
   * whatever happened inside the sheet, so there is nothing to refresh after.
   *
   * It is also the app's only exit interview. The management screen carries
   * a "Send feedback" row, a custom URL configured in the dashboard that
   * points at the same form the win-back screen offers a leaving free user.
   * RevenueCat opens it itself (Safari; `open_method: EXTERNAL`) and only
   * then reports the tap through `onManagementOptionSelected`, so opening it
   * here again would ask Safari twice. Nothing to do on that callback.
   */
  async function onManageSubscription() {
    track("settings_action", { action: "manage" });
    try {
      await presentCustomerCenter({
        // What the subscriber reached for inside the sheet. `cancel` and
        // `refund_request` are the churn intents RevenueCat's dashboard shows
        // only in aggregate; here they sit on the person's own timeline.
        onManagementOptionSelected: (event) => {
          track("customer_center_option", { option: event.option });
        },
        onFeedbackSurveyCompleted: ({ feedbackSurveyOptionId }) => {
          track("customer_center_survey", { option: feedbackSurveyOptionId });
        },
        onRefundRequestStarted: ({ productIdentifier }) => {
          track("customer_center_refund_started", { product: productIdentifier });
        },
        onPromotionalOfferSucceeded: () => {
          setMsg(t("settings.offer.applied"));
        },
      });
    } catch {
      setMsg(t("settings.manage.error"));
    }
  }

  async function onRestore() {
    try {
      const found = await restore();
      track("restore_attempted", { source: "settings", found });
      setMsg(found ? t("settings.restore.done") : t("settings.restore.none"));
    } catch {
      track("restore_attempted", { source: "settings", found: null });
      setMsg(t("settings.store.error"));
    }
  }

  // Replaying is for seeing the flow again, so it must not read as a reset —
  // it leaves every vehicle and record alone and adds one more vehicle on the
  // way through, which the confirmation says out loud before anything happens.
  function onReplayOnboarding() {
    Alert.alert(t("settings.replay.title"), t("settings.replay.body"), [
      { text: t("settings.replay.cancel"), style: "cancel" },
      {
        text: t("settings.replay.confirm"),
        onPress: () => {
          track("settings_action", { action: "replay_onboarding" });
          resetOnboarding();
          router.replace("/onboarding/welcome");
        },
      },
    ]);
  }

  /**
   * Switching units rewrites every stored reading, so the confirmation says the
   * number out loud before anything moves.
   *
   * The alternative — relabelling the digits and leaving them alone — would turn
   * a 51,771 mi car into a 51,771 km car and bring its next oil change due 5,000
   * kilometres later than it should. An app that promises an honest log cannot
   * quietly change what its numbers mean.
   */
  function onUnits() {
    const from = getDistanceUnit();
    const to: DistanceUnit = from === "mi" ? "km" : "mi";
    Alert.alert(
      t("settings.units.title", { unit: distanceUnitLabel(to) }),
      t("settings.units.body", {
        from: distanceUnitLabel(from),
        to: distanceUnitLabel(to),
        example: formatDistance(convertDistance(50000, from, to), to),
      }),
      [
        { text: t("settings.units.cancel"), style: "cancel" },
        {
          text: t("settings.units.confirm"),
          onPress: () => {
            changeDistanceUnit(to);
            track("settings_action", { action: "units", to });
          },
        },
      ]
    );
  }

  /**
   * Classic or the mascot look, on the same screen the launch prompt uses so
   * both previews are in view. It writes the override and reloads; the
   * `app_design` arm is left as it was.
   */
  function onTheme() {
    track("settings_action", { action: "look" });
    router.push(LOOK_FROM_SETTINGS_HREF);
  }

  const release = latestRelease();

  return (
    <Screen title={t("settings.title")}>
      <Card>
        <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>
          {t("settings.privacy")}
        </Text>
      </Card>

      {/* Sections, not a stack of full-width buttons. Every row here was a
          primary-looking control of the same weight, so "Export all records"
          and "Language: English (US)" shouted equally loudly and the screen
          read as a debug menu. Grouped under legends, a row is a place to go
          and the panel it sits in says what kind of thing it changes. */}
      <Section legend={t("settings.section.data")}>
        <ListRow title={t("settings.export")} onPress={onExport} right={<Chevron />} />
        <ListRow title={t("settings.intervals")} onPress={onIntervals} right={<Chevron />} />
      </Section>

      <Section legend={t("settings.section.reminders")}>
        <ListRow
          title={reminderLabel()}
          onPress={onReminders}
          // A blocked permission is a fault the user has to go and clear in
          // iOS Settings, and it is the one row on this screen that is not
          // simply a destination.
          status={reminders?.permission === "denied" ? "overdue" : undefined}
          right={<Chevron />}
        />
      </Section>

      {/* Held back until the entitlement resolves. Rendering the free rows in
          the meantime shows a paying subscriber an advert for what they already
          bought. */}
      {pro === null ? null : (
        <Section legend={t("settings.section.membership")}>
          {pro ? (
            <ListRow title={t("settings.manage")} onPress={onManageSubscription} right={<Chevron />} />
          ) : (
            <>
              <ListRow title={t("settings.upgrade")} onPress={onUpgrade} right={<Chevron />} />
              <ListRow title={t("settings.restore")} onPress={onRestore} right={<Chevron />} />
            </>
          )}
        </Section>
      )}

      <Section legend={t("settings.section.preferences")} onLongPress={() => router.push("/dev-warnings")}>
        <ListRow
          title={t("settings.units", { unit: distanceUnitLabel() })}
          onPress={onUnits}
          right={<Chevron />}
        />
        <ListRow
          title={t("settings.language", { language: LANGUAGE_NAMES[getLanguage()] })}
          onPress={() => router.push("/language")}
          right={<Chevron />}
        />
        <ListRow
          title={t("settings.theme", {
            theme: t(isRedesign() ? "settings.theme.mascot" : "settings.theme.classic"),
          })}
          onPress={onTheme}
          right={<Chevron />}
        />
        <ListRow title={t("settings.replay")} onPress={onReplayOnboarding} right={<Chevron />} />
      </Section>

      <Section legend={t("warnings.credits.legend")}>
        {release ? (
          <ListRow
            title={t("settings.whatsnew")}
            onPress={() => {
              track("settings_action", { action: "whats_new" });
              router.push(whatsNewHref(release.id, "settings"));
            }}
            right={<Chevron />}
          />
        ) : null}
        <ListRow title={t("warnings.credits.row")} onPress={() => router.push("/credits")} right={<Chevron />} />
      </Section>

      {msg ? (
        <Text style={{ ...tokens.text.body, color: tokens.color.textMuted }}>{msg}</Text>
      ) : null}
    </Screen>
  );
}

/** A legend and the panel of rows it names. */
function Section({ legend, children, onLongPress }: { legend: string; children: React.ReactNode; onLongPress?: () => void }) {
  return (
    <View style={{ gap: tokens.space.sm }}>
      <Text onLongPress={onLongPress} style={{ ...tokens.text.legend, color: tokens.color.textFaint }}>{legend}</Text>
      <Panel>
        <View style={{ padding: tokens.space.md, gap: tokens.space.xs }}>{children}</View>
      </Panel>
    </View>
  );
}

