import { FormError } from "../../../src/design/FormError";
import { useState } from "react";
import { Alert, Pressable, View, Text } from "react-native";
import * as Haptics from "expo-haptics";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Screen } from "../../../src/design/Screen";
import { Card } from "../../../src/design/Card";
import { Chip } from "../../../src/design/Chip";
import { Field } from "../../../src/design/Field";
import { Button } from "../../../src/design/Button";
import { WhenPicker, useWhen } from "../../../src/design/WhenPicker";
import { tokens } from "../../../src/design/tokens";
import { getVehicle } from "../../../src/db/vehicles";
import { addRecord } from "../../../src/db/records";
import { openWarnings, resolveWarning } from "../../../src/db/warnings";
import { warningsResolvedBy } from "../../../src/warnings/resolve";
import { TREAD_SERVICE, parseTread } from "../../../src/tires/tread";
import { requestReviewAfterLog } from "../../../src/review";
import { markLogged } from "../../../src/mascot/celebrate";
import { track } from "../../../src/analytics";
import { parseNumber } from "../../../src/format";
import { t } from "../../../src/i18n";
import { getDistanceUnit } from "../../../src/units";
import { distanceUnitLabel } from "../../../src/units/format";
import { serviceOptions } from "../../../src/schedule/names";
import { hasExplainer } from "../../../src/explain";
import { explainHref } from "../../../src/routes";

// The six people actually log. Everything else lives behind "Other". These are
// the stored identifiers, not the chip copy: the label comes from the schedule
// catalog so this list never has to hold a second, drifting copy of it.
const COMMON = [
  "Oil Change",
  "Tire Rotation",
  "Brake Inspection",
  "Air Filter",
  "Inspection",
  "Other",
];

export default function LogService() {
  // `type` arrives from the one-tap log actions and the explainer's "Log this
  // service". Any shipped service is accepted, and one outside the common six
  // gets its own chip. Anything unknown is ignored rather than stored: the
  // param is a shortcut, not an input.
  const { id, type: requested } = useLocalSearchParams<{ id: string; type?: string }>();
  const router = useRouter();
  const vehicle = getVehicle(id);
  const options = serviceOptions();
  const preset = options.some((s) => s.type === requested) ? requested : undefined;

  // The first chip is the default, so the two cannot drift apart.
  const [type, setType] = useState(preset ?? COMMON[0]);
  const when = useWhen();
  // Prefilled with the last reading, so the user edits three digits instead of
  // typing six. This field gets autofocus, not the type chips — the chips are
  // already answered.
  const [odometer, setOdometer] = useState(
    vehicle?.odometer === undefined ? "" : String(vehicle.odometer)
  );
  const [cost, setCost] = useState("");
  const [notes, setNotes] = useState("");
  // Only asked on a tire rotation, which is when a gauge is in someone's hand.
  const [tread, setTread] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const unit = getDistanceUnit();
  const services = options.filter((s) => COMMON.includes(s.type) || s.type === preset);

  async function onSave() {
    if (saving) return;
    setSaving(true);
    setError("");

    // A minus sign in a numeric field is a typo, not a reading. The odometer
    // has no negative side and a cost below zero is a refund this screen does
    // not model; both used to be stored and then silently ignored downstream.
    const odo = parseNumber(odometer);
    const price = parseNumber(cost);
    const treadMm = type === TREAD_SERVICE ? parseTread(tread, unit) : undefined;
    // Something typed that did not parse is refused, not dropped. Both fields
    // are optional, so an empty one is fine; a filled one that came back
    // `undefined` used to be stored as NULL, which lost the reading with no
    // word to the user — the same silent failure the onboarding odometer
    // screen already reports.
    if ((odometer.trim() && odo === undefined) || (cost.trim() && price === undefined) || treadMm === null) {
      setError(t("vehicleForms.number.invalid"));
      setSaving(false);
      return;
    }
    if ((odo !== undefined && odo < 0) || (price !== undefined && price < 0)) {
      setError(t("vehicleForms.log.error"));
      setSaving(false);
      return;
    }

    const performed = when.date();

    try {
      addRecord({
        vehicle_id: id,
        service_type: type,
        performed_at: performed.toISOString(),
        odometer: odo,
        cost: price,
        notes: notes.trim() || undefined,
        tread_mm: treadMm ?? undefined,
      });
    } catch {
      // Never clear the form on failure. The user's typing is the thing we protect.
      setError(t("vehicleForms.log.error"));
      setSaving(false);
      return;
    }

    // The service log is what the subscription pays for, and until this event
    // nothing past the paywall said whether anyone used it. What was logged
    // and which fields were filled, never the values.
    track("service_logged", {
      service_type: type,
      backdated: when.daysAgo !== 0,
      has_odometer: odo !== undefined,
      has_cost: price !== undefined,
      has_notes: notes.trim() !== "",
      has_tread: treadMm != null,
    });
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
    // The screen underneath shows the celebration (redesign only; classic
    // screens never read it).
    markLogged(id, type);
    offerToResolveWarnings(id, type);
    router.back();
    requestReviewAfterLog();
  }

  return (
    <Screen
      title={t("vehicleForms.log.title")}
      footer={
        <>
          <FormError message={error} />
          <Button label={t("vehicleForms.log.save")} onPress={onSave} disabled={saving} />
        </>
      }
    >
      <Card>
        <Text style={{ ...tokens.text.legend, color: tokens.color.textMuted }}>
          {t("vehicleForms.log.what")}
        </Text>
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: tokens.space.sm }}>
          {services.map((s) => (
            <Chip
              key={s.type}
              label={s.label}
              selected={s.type === type}
              onPress={() => setType(s.type)}
            />
          ))}
        </View>
        {hasExplainer(type) ? (
          <Pressable
            onPress={() => router.push(explainHref(type, "log_form", id))}
            hitSlop={8}
            accessibilityRole="button"
            style={{ alignSelf: "flex-start" }}
          >
            {({ pressed }) => (
              <Text
                style={{
                  ...tokens.text.legend,
                  color: pressed ? tokens.color.text : tokens.color.textMuted,
                  textDecorationLine: "underline",
                }}
              >
                {t("explain.open")}
              </Text>
            )}
          </Pressable>
        ) : null}
      </Card>
      <Card>
        <WhenPicker when={when} copy="vehicleForms.log" />
      </Card>
      <Card>
        <Field
          label={t("vehicleForms.log.odometer", { unit: distanceUnitLabel(unit) })}
          value={odometer}
          onChangeText={setOdometer}
          keyboardType="numeric"
          autoFocus
        />
        <Field
          label={t("vehicleForms.log.cost")}
          value={cost}
          onChangeText={setCost}
          keyboardType="numeric"
        />
        {type === TREAD_SERVICE ? (
          <Field
            label={t(unit === "mi" ? "vehicleForms.log.tread32" : "vehicleForms.log.treadMm")}
            value={tread}
            onChangeText={setTread}
            keyboardType="numeric"
          />
        ) : null}
        <Field label={t("vehicleForms.log.notes")} value={notes} onChangeText={setNotes} />
      </Card>
    </Screen>
  );
}

/** A logged service that can fix an open dashboard light asks whether it did: a confirm, never silent. */
function offerToResolveWarnings(vehicleId: string, serviceType: string) {
  const matches = warningsResolvedBy(serviceType, openWarnings(vehicleId));
  if (matches.length === 0) return;
  Alert.alert(t("warnings.item.resolveAsk", { symbol: t(`warnings.symbol.${matches[0].symbol}.name`) }), undefined, [
    { text: t("warnings.item.resolveNo"), style: "cancel" },
    {
      text: t("warnings.item.resolveYes"),
      onPress: () => {
        for (const w of matches) {
          resolveWarning(w.id, "service_logged");
          track("warning_resolved", { symbol: w.symbol, how: "service_logged" });
        }
      },
    },
  ]);
}
