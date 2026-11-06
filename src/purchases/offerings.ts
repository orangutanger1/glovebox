/** Which of the two RevenueCat offerings a paywall draws. */
export type OfferingId = "default" | "discount";

/** The event-property name for an offering, kept as the sheet reported it so
 *  the funnel keeps comparing to itself: "current" for the default. */
export type OfferingLabel = "current" | "discount";

export function offeringLabel(offering: OfferingId): OfferingLabel {
  return offering === "default" ? "current" : "discount";
}
