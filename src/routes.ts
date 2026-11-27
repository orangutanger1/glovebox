import type { OfferingId } from "./purchases/offerings";

/**
 * The app's hrefs, built in one place, and the parsers for the screens that
 * read a query protocol back. Producers that live outside a screen (reminders,
 * the widget, the paywall promise, the launch) build their hrefs here rather
 * than by hand. Nothing in app/ is imported: this is the contract both sides
 * share.
 */

export const vehicleHref = (vehicleId: string) => `/vehicle/${vehicleId}` as const;

export const editHref = (vehicleId: string) => `/vehicle/${vehicleId}/edit` as const;

/** The log form, opened on `type` when one is given. */
export const logHref = (vehicleId: string, type?: string) =>
  type
    ? (`/vehicle/${vehicleId}/log?type=${encodeURIComponent(type)}` as const)
    : (`/vehicle/${vehicleId}/log` as const);

export const fuelHref = (vehicleId: string) => `/vehicle/${vehicleId}/fuel` as const;

export const fuelNewHref = (vehicleId: string) => `/vehicle/${vehicleId}/fuel/new` as const;

/** An existing document when `documentId` is given, the empty form otherwise. */
export const documentHref = (vehicleId: string, documentId?: string) =>
  documentId
    ? (`/vehicle/${vehicleId}/document?doc=${documentId}` as const)
    : (`/vehicle/${vehicleId}/document` as const);

/** The warning-light reader; with `symbol`, straight to that symbol's card (picked from the list). */
export const warningHref = (vehicleId: string, symbol?: string) =>
  symbol
    ? (`/vehicle/${vehicleId}/warning?symbol=${encodeURIComponent(symbol)}` as const)
    : (`/vehicle/${vehicleId}/warning` as const);

/** The symbol grid, for anyone who'd rather not use the camera. */
export const warningPickHref = (vehicleId: string) => `/vehicle/${vehicleId}/warning-pick` as const;

/** Where a card was opened from, as `explainer_opened.source` reports it. */
export type ExplainSource = "service_row" | "due_row" | "notification" | "log_form";

const EXPLAIN_SOURCES: readonly ExplainSource[] = ["service_row", "due_row", "notification", "log_form"];

/** The route that opens a service explainer. `vehicle` lets the card read that
 *  car's own schedule; without it the card shows the interval alone. */
export function explainHref(type: string, source: ExplainSource, vehicleId?: string) {
  const params = [`type=${encodeURIComponent(type)}`, `source=${source}`];
  if (vehicleId) params.push(`vehicle=${encodeURIComponent(vehicleId)}`);
  return `/explain?${params.join("&")}` as const;
}

/** An unknown or missing source reads as a service row. */
export function parseExplainParams(params: { type?: string; vehicle?: string; source?: string }): {
  type: string;
  vehicleId: string | undefined;
  source: ExplainSource;
} {
  return {
    type: params.type ?? "",
    vehicleId: params.vehicle,
    source: EXPLAIN_SOURCES.includes(params.source as ExplainSource)
      ? (params.source as ExplainSource)
      : "service_row",
  };
}

/** Where a check-in was opened from, as `odometer_checkin.source` reports it. */
export type CheckinSource = "notification" | "vehicle";

export const checkinHref = (vehicleId: string, source: "notification" | "vehicle" | "plan") =>
  `/checkin?vehicle=${vehicleId}&source=${source}` as const;

/**
 * Only a reminder tap counts as "notification"; every other opener, "plan"
 * included, reports as "vehicle".
 */
export function parseCheckinSource(source: string | undefined): CheckinSource {
  return source === "notification" ? "notification" : "vehicle";
}

export const paywallHref = (offering: OfferingId, source: string) =>
  `/paywall?offering=${encodeURIComponent(offering)}&source=${encodeURIComponent(source)}` as const;

export function parsePaywallParams(params: { offering?: string; source?: string }): {
  offering: OfferingId;
  source: string;
} {
  return {
    offering: params.offering === "discount" ? "discount" : "default",
    source: params.source ?? "unknown",
  };
}

/** The offer screen relaunched as the wall, for an install with no entitlement. */
export const WALLED_OFFER_HREF = "/onboarding/offer?walled=1";

/** The one-time look choice (Classic or Mascot). */
export const LOOK_HREF = "/look";
/** The same screen opened from Settings: a Cancel, and back to Settings after. */
export const LOOK_FROM_SETTINGS_HREF = "/look?from=settings";

export function parseWalled(params: { walled?: string }): boolean {
  return params.walled === "1";
}

export const whatsNewHref = (releaseId: string, from?: "settings") =>
  from
    ? (`/whatsnew?release=${encodeURIComponent(releaseId)}&from=${from}` as const)
    : (`/whatsnew?release=${encodeURIComponent(releaseId)}` as const);

/**
 * The garage, with the car pushed on top when there is one: the end of
 * onboarding must not sit behind the car for a back-swipe to walk into, and
 * the car alone as the whole stack has no back chevron to the garage, where
 * settings live.
 */
export function openVehicleOverGarage(
  router: { replace(href: "/"): void; push(href: string): void },
  vehicleId: string | undefined
): void {
  router.replace("/");
  if (vehicleId) router.push(vehicleHref(vehicleId));
}
