import { ActionSheetIOS, Alert, Platform } from "react-native";
import { t } from "../i18n";
import type { Vehicle } from "../db/vehicles";

/**
 * "Log a service" from a screen that isn't one car's: straight to the form
 * with one car, a choice with several, adding a car with none. Shared by both
 * looks' home screens so the button behaves the same in each.
 */
export function pickVehicleToLog(
  vehicles: readonly Vehicle[],
  onPick: (vehicleId: string) => void,
  onNone: () => void,
): void {
  if (vehicles.length === 0) return onNone();
  if (vehicles.length === 1) return onPick(vehicles[0].id);
  const names = vehicles.map((v) => v.name);
  if (Platform.OS === "ios") {
    ActionSheetIOS.showActionSheetWithOptions(
      { options: [...names, t("vehicle.delete.cancel")], cancelButtonIndex: names.length },
      (i) => {
        if (i < names.length) onPick(vehicles[i].id);
      },
    );
    return;
  }
  Alert.alert(t("redesign.plus"), undefined, [
    ...vehicles.map((v) => ({ text: v.name, onPress: () => onPick(v.id) })),
    { text: t("vehicle.delete.cancel"), style: "cancel" as const },
  ]);
}
