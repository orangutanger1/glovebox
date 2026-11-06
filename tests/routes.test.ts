import {
  checkinHref,
  documentHref,
  editHref,
  explainHref,
  fuelHref,
  fuelNewHref,
  logHref,
  openVehicleOverGarage,
  parseExplainParams,
  paywallHref,
  parseCheckinSource,
  parsePaywallParams,
  parseWalled,
  rateHref,
  vehicleHref,
  WALLED_OFFER_HREF,
  whatsNewHref,
} from "../src/routes";

test("builders produce the hrefs the screens are registered under", () => {
  expect(vehicleHref("v1")).toBe("/vehicle/v1");
  expect(documentHref("v1", "d1")).toBe("/vehicle/v1/document?doc=d1");
  expect(documentHref("v1")).toBe("/vehicle/v1/document");
  expect(editHref("v1")).toBe("/vehicle/v1/edit");
  expect(logHref("v1")).toBe("/vehicle/v1/log");
  expect(logHref("v1", "Oil Change")).toBe("/vehicle/v1/log?type=Oil%20Change");
  expect(fuelHref("v1")).toBe("/vehicle/v1/fuel");
  expect(fuelNewHref("v1")).toBe("/vehicle/v1/fuel/new");
  expect(checkinHref("v1", "notification")).toBe("/checkin?vehicle=v1&source=notification");
  expect(paywallHref("discount", "trial menu")).toBe("/paywall?offering=discount&source=trial%20menu");
  expect(whatsNewHref("2026.11")).toBe("/whatsnew?release=2026.11");
  expect(rateHref("2026.11")).toBe("/rate?release=2026.11");
  expect(WALLED_OFFER_HREF).toBe("/onboarding/offer?walled=1");
});

test("paywall params round-trip, with defaults for anything else", () => {
  expect(parsePaywallParams({ offering: "discount", source: "trial" })).toEqual({
    offering: "discount",
    source: "trial",
  });
  expect(parsePaywallParams({ offering: "other" })).toEqual({ offering: "default", source: "unknown" });
});

test("walled only for the exact flag", () => {
  expect(parseWalled({ walled: "1" })).toBe(true);
  expect(parseWalled({ walled: "true" })).toBe(false);
  expect(parseWalled({})).toBe(false);
});

test("only a reminder tap reports as a notification check-in", () => {
  expect(parseCheckinSource("notification")).toBe("notification");
  expect(parseCheckinSource("plan")).toBe("vehicle");
  expect(parseCheckinSource(undefined)).toBe("vehicle");
});

test("the car opens over the garage, or the garage alone", () => {
  const calls: string[] = [];
  const router = { replace: (h: string) => calls.push(`replace:${h}`), push: (h: string) => calls.push(h) };
  openVehicleOverGarage(router, "v1");
  openVehicleOverGarage(router, undefined);
  expect(calls).toEqual(["replace:/", "/vehicle/v1", "replace:/"]);
});

test("explain href encodes the type and carries source and vehicle", () => {
  expect(explainHref("Oil Change", "due_row", "v1")).toBe("/explain?type=Oil%20Change&source=due_row&vehicle=v1");
  expect(explainHref("Spark Plugs", "log_form")).toBe("/explain?type=Spark%20Plugs&source=log_form");
});

test("explain params read back, an unknown source as a service row", () => {
  expect(parseExplainParams({ type: "Oil Change", vehicle: "v1", source: "notification" })).toEqual({
    type: "Oil Change",
    vehicleId: "v1",
    source: "notification",
  });
  expect(parseExplainParams({ source: "elsewhere" })).toEqual({
    type: "",
    vehicleId: undefined,
    source: "service_row",
  });
});
