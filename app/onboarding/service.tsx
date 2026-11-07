import { useMemo, useState } from "react";
import { Button } from "../../src/design/Button";
import { ChipRow } from "../../src/design/ChipRow";
import { t } from "../../src/i18n";
import { serviceName } from "../../src/schedule/names";
import { getAnswers } from "../../src/onboarding";
import { answerService, recordType } from "../../src/onboarding/answer";
import { WHEN_ANSWERS } from "../../src/onboarding/when";
import { OnboardingScreen } from "../../src/onboarding/Screen";
import { useAdvance } from "../../src/onboarding/nav";
import { trackQuizAnswer, trackStepBlocked } from "../../src/analytics";
import {
  SERVICE_TYPES,
  SERVICE_WHEN,
  type ServiceTypeAnswer,
  type ServiceWhenAnswer,
} from "../../src/onboarding/state";

export default function OnboardingService() {
  const advance = useAdvance("service");
  const saved = useMemo(getAnswers, []);
  const [type, setType] = useState<ServiceTypeAnswer | null>(saved.service ?? null);
  const [when, setWhen] = useState<ServiceWhenAnswer | null>(saved.serviceWhen ?? null);

  // Both halves of the answer are required. The chips used to advance the
  // screen on tap, which meant a mis-tap committed a service record and moved
  // the flow on, with no route back to the screen that wrote it.
  const valid = type !== null && when !== null;

  // Built at render rather than at import: both label sets are copy, and a
  // module-level const would freeze whichever language was active when this
  // file was first pulled in.
  const types = useMemo(
    () =>
      SERVICE_TYPES.map((value) => ({
        value,
        label:
          value === "Something else"
            ? t("onboardingB.service.somethingElse")
            : serviceName(value),
      })),
    []
  );
  const whens = useMemo(
    () => SERVICE_WHEN.map((value) => ({ value, label: t(WHEN_ANSWERS[value].key) })),
    []
  );

  function onContinue() {
    if (!valid) return;
    answerService(type, when);
    trackQuizAnswer("service", { service: recordType(type), when });
    advance();
  }

  return (
    <OnboardingScreen
      route="service"
      title={t("onboardingB.service.title")}
      subtitle={t("onboardingB.service.subtitle")}
      footer={
        <Button
          label={t("onboardingA.continue")}
          onPress={onContinue}
          disabled={!valid}
          // One screen, two questions. Which of the two is unanswered is the
          // point of the report: the second chip row is dimmed until the first
          // is answered, and people stalling on that row means the staged
          // reveal is failing, not that the question is unwelcome.
          onBlockedPress={() =>
            trackStepBlocked("service", type === null ? "type_unanswered" : "when_unanswered")
          }
        />
      }
    >
      <ChipRow
        legend={t("onboardingB.service.legend")}
        options={types}
        selected={type ? [type] : []}
        onPress={setType}
      />

      {/* Rendered from mount, dimmed until there is something to date. The row
          used to appear only after a type was picked, which meant one screen
          silently required two answers: the user answered the question they
          could see, reached for Continue, and found a second question in the
          space the button had been. A control that is visibly not live yet is
          the shape of the question stated up front. */}
      <ChipRow
        legend={
          type === null
            ? t("onboardingB.service.whenPending")
            : type === "Something else"
              ? t("onboardingB.service.whenOther")
              : t("onboardingB.service.when", { service: serviceName(type) })
        }
        options={whens}
        selected={when ? [when] : []}
        onPress={setWhen}
        disabled={type === null}
      />
    </OnboardingScreen>
  );
}
