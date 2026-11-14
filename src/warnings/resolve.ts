import type { WarningLight } from "../db/warnings";

/** Which logged services can fix which lights (service type ids from src/schedule). "*" = any service. */
export const RESOLVED_BY: Record<string, string[]> = {
  brake_system: ["Brake Inspection"],
  abs: ["Brake Inspection"],
  oil_pressure: ["Oil Change"],
  oil_level: ["Oil Change"],
  tpms: ["Tire Rotation"],
  charging: ["Battery Check"],
  coolant_temp: ["Coolant Flush"],
  service_wrench: ["*"],
};

/** The open items a just-logged service might have fixed. Asked, never resolved silently. */
export function warningsResolvedBy(serviceType: string, open: WarningLight[]): WarningLight[] {
  return open.filter((w) => {
    const by = RESOLVED_BY[w.symbol];
    return !!by && (by.includes("*") || by.includes(serviceType));
  });
}
