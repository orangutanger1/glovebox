import type { Entry, Fragment } from "../types";
import { checkin } from "./checkin";
import { documents } from "./documents";
import { evidence } from "./evidence";
import { explain } from "./explain";
import { features } from "./features";
import { fuel } from "./fuel";
import { garage } from "./garage";
import { insights } from "./insights";
import { intervals } from "./intervals";
import { language } from "./language";
import { layout } from "./layout";
import { offer } from "./offer";
import { onboardingA } from "./onboardingA";
import { onboardingB } from "./onboardingB";
import { onboardingC } from "./onboardingC";
import { pain } from "./pain";
import { paywall } from "./paywall";
import { plan } from "./plan";
import { redesign } from "./redesign";
import { service } from "./service";
import { settings } from "./settings";
import { subscribed } from "./subscribed";
import { survey } from "./survey";
import { system } from "./system";
import { unit } from "./unit";
import { vehicle } from "./vehicle";
import { vehicleForms } from "./vehicleForms";
import { warnings } from "./warnings";
import { whatsnew } from "./whatsnew";

/**
 * The English catalog: every string the app can put on the glass, assembled from
 * one fragment per screen or module.
 *
 * English is both a shipped language and the floor under every other one — `t`
 * falls back to this object key by key, so a translation that arrives late shows
 * an English sentence rather than a raw key. That makes this file the definition
 * of "complete": a language is finished when its key set equals this one, which
 * `tests/i18n.test.ts` checks rather than trusting a reviewer to count 380 keys.
 *
 * Fragments are spread in one flat namespace on purpose. Two fragments claiming
 * the same key would silently overwrite each other here, so the same test asserts
 * that the sum of the fragment sizes equals the size of the merge.
 */
export const FRAGMENTS: Record<string, Fragment> = {
  checkin,
  documents,
  evidence,
  explain,
  features,
  fuel,
  garage,
  insights,
  intervals,
  language,
  layout,
  offer,
  onboardingA,
  onboardingB,
  onboardingC,
  pain,
  paywall,
  plan,
  redesign,
  service,
  settings,
  subscribed,
  survey,
  system,
  unit,
  vehicle,
  vehicleForms,
  warnings,
  whatsnew,
};

export const en: Record<string, Entry> = Object.assign({}, ...Object.values(FRAGMENTS)) as Record<
  string,
  Entry
>;
