import type { WarningLight } from "../db/warnings";
import { t } from "../i18n";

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

/** The confirm after a logged service. It names every light Yes resolves, so none is closed without being asked. */
export function resolvePrompt(matches: WarningLight[]): string {
  const names = matches.map((w) => t(`warnings.symbol.${w.symbol}.name`)).join(", ");
  return t("warnings.item.resolveAsk", { symbol: names });
}
