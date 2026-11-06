import type { OfferingId } from "./purchases/offerings";

/**
 * The app's hrefs, built in one place, and the parsers for the screens that
 * read a query protocol back. Producers that live outside a screen (reminders,
 * the widget, the paywall promise, the launch) build their hrefs here rather
 * than by hand. Nothing in app/ is imported: this is the contract both sides
 * share.
 */

export const vehicleHref = (vehicleId: string) => `/vehicle/${vehicleId}` as const;

export const documentHref = (vehicleId: string, documentId: string) =>
  `/vehicle/${vehicleId}/document?doc=${documentId}` as const;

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

export function parseWalled(params: { walled?: string }): boolean {
  return params.walled === "1";
}

export const whatsNewHref = (releaseId: string) =>
  `/whatsnew?release=${encodeURIComponent(releaseId)}` as const;

export const rateHref = (releaseId: string) =>
  `/rate?release=${encodeURIComponent(releaseId)}` as const;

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
