import { useMemo } from "react";
import { readFindings, type OnboardingFindings } from "./findings";

/** Memoised per mount: the underlying rows cannot change while the flow is on
 *  screen. */
export function useOnboardingFindings(): OnboardingFindings {
  return useMemo(readFindings, []);
}
