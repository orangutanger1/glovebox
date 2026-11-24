import { en } from "../src/i18n/catalog/en";
import { LANGUAGES, resetFormatters, setLanguage, t, type Vars } from "../src/i18n";

/**
 * Renders every string of every shipped language, the way the app would.
 *
 * This is the test that stands in for opening the app sixteen times. A catalog
 * can pass key-parity and still be broken on the glass: a placeholder renamed by
 * a translator leaves `{count}` printed in the middle of a sentence, a plural
 * entry missing the category a language actually selects renders empty, and a key
 * that no catalog defines silently prints itself. All three are invisible to a
 * type check and obvious here.
 *
 * Counts are chosen to hit every CLDR category in the set: 1 (one), 2 and 3 (few
 * in Polish), 5 and 11 (many), 0 and 21 (other in some, few/many in others), and
 * 1.5, which is the fractional case Polish spells differently again.
 */
const COUNTS = [0, 1, 2, 3, 5, 11, 21, 1.5];

/** A plausible value per placeholder, by name — numbers where the sentence does
 *  arithmetic on them, already-formatted strings where the app formats first. */
const SAMPLES: Record<string, string | number> = {
  count: 3,
  rating: "4.7",
  total: 12,
  logged: 4,
  soon: 2,
  index: 3,
  min: "1900",
  max: "2028",
  value: 51771,
  apps: 9,
  negative: 691,
  step: 3,
  name: "2019 Civic",
  vehicle: "2019 Civic",
  car: "Civic",
  service: "Oil Change",
  symbol: "Oil pressure",
  date: "14 Sep 2026",
  due: "1 Nov",
  services: "Oil Change, Tire Rotation",
  distance: "51,771 mi",
  projected: "63,771 mi",
  unit: "mi",
  from: "mi",
  to: "km",
  example: "80,467 km",
  cost: "79",
  // The cited-statistics screen: a percentage the screen has already formatted,
  // and the publication it is credited to.
  percent: 41,
  overdue: "CARFAX 2025",
  default: "6 months · 5,000 mi",
  // A service explainer's schedule line: the interval, already formatted.
  interval: "6 months · 5,000 mi",
  language: "English (US)",
  theme: "Classic",
  // The paywall: prices and the trial's own price are StoreKit's already-
  // localised strings, and the discount is arithmetic on them, not typed here.
  price: "$4.99",
  intro: "$0.99",
  pct: 38,
  reading: "51,771",
  detail: "Geico",
  when: "Expires 14 Sep 2026",
  document: "Insurance",
  // Tire tread: a gauge reading, and the history row it is appended to.
  base: "14 Sep 2026 · 51,771 mi",
  tread: "5/32″",
  depth: "3/32″",
};

const varsFor = (key: string, count?: number): Vars => {
  const entry = en[key];
  const values = typeof entry === "string" ? [entry] : Object.values(entry);
  const vars: Vars = {};
  for (const value of values) {
    for (const [, name] of value.matchAll(/\{(\w+)\}/g)) {
      const sample = SAMPLES[name];
      if (sample === undefined) throw new Error(`no sample value for {${name}} in ${key}`);
      vars[name] = sample;
    }
  }
  if (count !== undefined) vars.count = count;
  return vars;
};

describe.each(LANGUAGES)("%s renders every string", (language) => {
  beforeAll(() => {
    setLanguage(language);
    resetFormatters();
  });

  test("with no placeholder left unfilled and nothing blank", () => {
    for (const key of Object.keys(en)) {
      const counts = typeof en[key] === "string" ? [undefined] : COUNTS;
      for (const count of counts) {
        const rendered = t(key, varsFor(key, count));
        expect({ key, count, has: rendered.includes("{") }).toEqual({
          key,
          count,
          has: false,
        });
        expect(rendered.trim().length).toBeGreaterThan(0);
        // A key rendering as itself means no catalog defines it — the one failure
        // the fallback chain cannot paper over.
        expect(rendered).not.toBe(key);
      }
    }
  });

  test("without borrowing English for a key its own catalog should own", () => {
    // Regional overlays are supposed to fall through, so they are exempt; a base
    // language that renders the English sentence has a hole in its catalog.
    if (language === "en" || language.includes("-")) return;
    const englishByKey = new Map<string, string>();
    setLanguage("en");
    resetFormatters();
    for (const key of Object.keys(en)) englishByKey.set(key, t(key, varsFor(key, 3)));

    setLanguage(language);
    resetFormatters();
    const identical = Object.keys(en).filter(
      (key) => t(key, varsFor(key, 3)) === englishByKey.get(key)
    );

    // A translated catalog still renders some strings identically to English, and
    // every one of those has a reason:
    //   unit./service./intervals.  a language borrows the word outright (Garage,
    //                              Service, km) or the abbreviation is universal
    //   *.status.ok, badge.pro     "OK" and "Pro" crossed intact
    //   language.system            "System" is the same word in most of the set
    //   *Placeholder, *.model      a car brand, a model name, or a number
    //   *.onFileValue, vehicle.row.*  pure templates: "{logged} / {total}"
    //   system.csv.*               the export's cell values are held stable on
    //                              purpose, so a spreadsheet parses the same file
    //                              whatever language wrote it
    //   *percent                   a number and a percent sign, and nothing
    //                              else. The only thing that varies is the
    //                              space in front of it, which several
    //                              languages do not take
    //   vehicle.body.*             body styles a market names in English:
    //                              SUV everywhere, plus Sedan/Hatchback/
    //                              Pickup/Van where that is the owner's word.
    //                              wagon and coupe stay guarded — those are
    //                              Kombi, Break, Perua, Coupé.
    //   paywall.title              "Wrenchy Pro" is the product's name, not a
    //                              sentence to translate
    //   paywall.review.quote/name  a customer's own words and her name, quoted
    //                              rather than rewritten in translation
    //   it paywall.privacy         Italian uses the English loanword "Privacy"
    //   nl paywall.per.week        Dutch "per week" is spelled the same as English
    //   *  survey.source.(tiktok|instagram|youtube)  brand names, never translated
    //   documents.row.detail       a pure template: "{detail} · {when}"
    //   redesign.task.on/car.next  pure templates: "{vehicle} · {detail}",
    //                              "{service}: {when}"
    //   redesign.tab.garage        the same loanword as garage.title
    //   system.notify.group.body   a pure template: "{vehicle} · {services}."
    const BORROWED =
      /^(unit|service|intervals)\.|\.status\.ok$|^offer\.badge\.pro$|^language\.system$|^(garage\.title|layout\.garage)$|Placeholder(\.|$)|^onboardingA\.odometer\.placeholder\.|^onboardingA\.vehicle\.model$|^vehicleForms\.new\.name$|^onboardingC\.(question|results\.onFileValue)$|^vehicle\.row\.date|^system\.csv\.|^onboardingB\.service\.legend$|[Pp]ercent$|^vehicle\.body\.(sedan|hatchback|suv|pickup|van)$|^paywall\.title$|^paywall\.review\.(quote|name)$|^paywall\.privacy$|^paywall\.per\.week$|^survey\.source\.(tiktok|instagram|youtube)$|^documents\.row\.detail$|^redesign\.(task\.on|car\.next|tab\.garage)$|^documents\.form\.photos$|^system\.notify\.group\.body$|^warnings\.notify\.title$|^warnings\.symbol\.(abs|adblue_def|dpf|airbag|cruise|eco_mode|auto_start_stop)\.name$/;
    for (const key of identical) expect({ language, key }).toEqual({ language, key: expect.stringMatching(BORROWED) });
  });
});
