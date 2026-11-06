import { useMemo, useState } from "react";
import { Button } from "../../src/design/Button";
import { OptionCards } from "../../src/design/OptionCards";
import { t } from "../../src/i18n";
import { getAnswers, setAnswers } from "../../src/onboarding";
import { OnboardingScreen } from "../../src/onboarding/Screen";
import { useAdvance } from "../../src/onboarding/nav";
import { trackQuizAnswer, trackStepBlocked } from "../../src/analytics";
import { WORRY_ANSWERS, type WorryAnswer } from "../../src/onboarding/state";

const LABEL_KEYS: Record<WorryAnswer, string> = {
  bills: "onboardingB.worry.bills",
  missed: "onboardingB.worry.missed",
  records: "onboardingB.worry.records",
  resale: "onboardingB.worry.resale",
  upsell: "onboardingB.worry.upsell",
};

/**
 * The last question, and now a required one.
 *
 * Every screen in onboarding is mandatory. Continue stays shut until one chip
 * is on, and the chips are multi-select, so the cost of the requirement is a
 * single tap.
 */
export default function OnboardingWorry() {
  const advance = useAdvance("worry");
  const [worries, setWorries] = useState<WorryAnswer[]>(() => getAnswers().worries ?? []);

  const options = useMemo(
    () => WORRY_ANSWERS.map((value) => ({ value, label: t(LABEL_KEYS[value]) })),
    []
  );

  function toggle(value: WorryAnswer) {
    setWorries((current) =>
      current.includes(value) ? current.filter((w) => w !== value) : [...current, value]
    );
  }

  function onContinue() {
    if (worries.length === 0) return;
    // Stored in the question's order rather than the tap order, so two users
    // who picked the same things report the same answer.
    const chosen = WORRY_ANSWERS.filter((w) => worries.includes(w));
    setAnswers({ worries: chosen });
    trackQuizAnswer("worry", { worries: chosen });
    advance();
  }

  return (
    <OnboardingScreen
      route="worry"
      title={t("onboardingB.worry.title")}
      subtitle={t("onboardingB.worry.subtitle")}
      footer={
        <Button
          label={t("onboardingA.continue")}
          onPress={onContinue}
          disabled={worries.length === 0}
          onBlockedPress={() => trackStepBlocked("worry", "unanswered")}
        />
      }
    >
      <OptionCards options={options} selected={worries} onPress={toggle} />
    </OnboardingScreen>
  );
}
