// Screenshot harness: demo garage for one store locale and one app_design arm.
// URL: /?loc=de-DE&arm=a|b  (arm a = redesign, b = classic)
import { getDb } from "../src/db/client";
import { setState } from "../src/db/state";
import { DESIGN_KEY, resetDesignCache } from "../src/design/theme";
import { completeOnboarding, setOnboardingName } from "../src/onboarding";
import { createVehicle } from "../src/db/vehicles";
import { addRecord } from "../src/db/records";
import { setLanguage, t, type Language } from "../src/i18n";
import { setDistanceUnit } from "../src/units";
import { setCurrency, defaultCurrencyFor } from "../src/money";

const LOC: Record<string, { lang: Language; region: string; name: string; fx: number }> = {
  "en-US": { lang: "en", region: "US", name: "Sam", fx: 1 },
  "en-GB": { lang: "en-GB", region: "GB", name: "Sam", fx: 0.8 },
  "en-AU": { lang: "en-AU", region: "AU", name: "Sam", fx: 1.5 },
  "en-CA": { lang: "en-CA", region: "CA", name: "Sam", fx: 1.4 },
  "de-DE": { lang: "de", region: "DE", name: "Lukas", fx: 0.9 },
  "fr-FR": { lang: "fr", region: "FR", name: "Camille", fx: 0.9 },
  "fr-CA": { lang: "fr-CA", region: "CA", name: "Camille", fx: 1.4 },
  "es-ES": { lang: "es", region: "ES", name: "Lucía", fx: 0.9 },
  "es-MX": { lang: "es-MX", region: "MX", name: "Diego", fx: 18 },
  it: { lang: "it", region: "IT", name: "Marco", fx: 0.9 },
  "nl-NL": { lang: "nl", region: "NL", name: "Daan", fx: 0.9 },
  pl: { lang: "pl", region: "PL", name: "Kasia", fx: 4 },
  "pt-BR": { lang: "pt-BR", region: "BR", name: "Lucas", fx: 5 },
  sv: { lang: "sv", region: "SE", name: "Erik", fx: 10 },
  ja: { lang: "ja", region: "JP", name: "翔太", fx: 150 },
  ko: { lang: "ko", region: "KR", name: "민준", fx: 1400 },
};
const MI_ONLY = new Set(["US", "GB"]);

function daysAgo(n: number): string {
  const d = new Date();
  d.setDate(d.getDate() - n);
  d.setHours(10, 0, 0, 0);
  return d.toISOString();
}

export function harnessBoot(): { redesign: boolean; loc: string } {
  const q = new URLSearchParams(globalThis.location?.search ?? "");
  const loc = q.get("loc") ?? "en-US";
  const L = LOC[loc] ?? LOC["en-US"];
  const redesign = (q.get("arm") ?? "b") === "a";
  const g = globalThis as { __LANG?: string; __REGION?: string };
  g.__LANG = L.lang;
  g.__REGION = L.region;
  setLanguage(L.lang);
  (globalThis as { __t?: unknown }).__t = t;
  getDb();
  setState(DESIGN_KEY, redesign ? "redesign" : "classic");
  resetDesignCache();
  const km = !MI_ONLY.has(L.region);
  setDistanceUnit(km ? "km" : "mi");
  setCurrency(defaultCurrencyFor(L.region));
  completeOnboarding();
  setOnboardingName(L.name);

  // Distances are written in the display unit. Oil change interval: 5,000 mi / 10,000 km.
  const D = (mi: number) => (km ? Math.round((mi * 1.609344) / 10) * 10 : mi);
  const money = (usd: number) => {
    const v = usd * L.fx;
    return L.fx >= 100 ? Math.round(v / 100) * 100 : L.fx >= 4 ? Math.round(v) : Math.round(v * 100) / 100;
  };
  const oilEvery = km ? 10000 : 5000;

  const mazdaOdo = D(48210);
  const mazda = createVehicle({ name: "Mazda CX-5", make: "Mazda", model: "CX-5", year: 2019, odometer: mazdaOdo });
  const m = (type: string, days: number, odo: number | undefined, cost?: number, notes?: string) =>
    addRecord({ vehicle_id: mazda.id, service_type: type, performed_at: daysAgo(days), odometer: odo, cost: cost === undefined ? undefined : money(cost), notes });
  m("Oil Change", 560, mazdaOdo - D(14800), 59.99);
  m("Oil Change", 380, mazdaOdo - D(9900), 64.9);
  m("Coolant Flush", 487, mazdaOdo - D(14600), 129);
  m("Brake Inspection", 338, mazdaOdo - D(9500), 412, "Front pads and rotors");
  m("Wiper Blades", 317, undefined, 32);
  m("Air Filter", 236, mazdaOdo - D(6400), 24);
  m("Registration", 196, undefined, 168);
  m("Oil Change", 212, mazdaOdo - oilEvery - (km ? 340 : 210), 64.9);
  m("Battery Check", 164, mazdaOdo - D(3100));
  m("Tire Rotation", 104, mazdaOdo - D(2300), 25);

  const fordOdo = D(101475);
  const ford = createVehicle({ name: "Ford F-150", make: "Ford", model: "F-150", year: 2017, odometer: fordOdo });
  addRecord({ vehicle_id: ford.id, service_type: "Oil Change", performed_at: daysAgo(74), odometer: fordOdo - D(1675), cost: money(79.99) });
  addRecord({ vehicle_id: ford.id, service_type: "Tire Rotation", performed_at: daysAgo(74), odometer: fordOdo - D(1675), cost: money(30) });
  addRecord({ vehicle_id: ford.id, service_type: "Brake Inspection", performed_at: daysAgo(330), odometer: fordOdo - D(9100), });

  const teslaOdo = D(28003);
  const tesla = createVehicle({ name: "Tesla Model 3", make: "Tesla", model: "Model 3", year: 2022, odometer: teslaOdo });
  addRecord({ vehicle_id: tesla.id, service_type: "Tire Rotation", performed_at: daysAgo(150), odometer: teslaOdo - D(4700), });
  addRecord({ vehicle_id: tesla.id, service_type: "Cabin Air Filter", performed_at: daysAgo(200), odometer: teslaOdo - D(5600), cost: money(45) });
  for (const [v, fixed] of [[mazda, "mazda"], [ford, "ford"], [tesla, "tesla"]] as const) {
    getDb().runSync("UPDATE vehicles SET id = ? WHERE id = ?", [fixed, v.id]);
    getDb().runSync("UPDATE service_records SET vehicle_id = ? WHERE vehicle_id = ?", [fixed, v.id]);
  }
  (globalThis as { __SEED?: unknown }).__SEED = getDb().getAllSync("SELECT id FROM vehicles");
  return { redesign, loc };
}
