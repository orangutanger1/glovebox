import { useCallback, useEffect, useRef, useState } from "react";
import { Alert } from "react-native";
import { useFocusEffect, type useRouter } from "expo-router";
import { listVehicles, softDeleteVehicle, type Vehicle } from "../db/vehicles";
import { presentPaywall } from "../purchases";
import { track } from "../analytics";
import { isOnboarded } from "../onboarding";
import { t } from "../i18n";

type Router = ReturnType<typeof useRouter>;

/**
 * Behaviour both arms of `app_design` share. Each arm draws its own screens;
 * what they do — deletes, undo, the add-vehicle paywall, the funnel events the
 * A/B read compares — lives here so the arms cannot drift apart.
 */

export const UNDO_WINDOW_MS = 8000;

/** Three rather than ten: the fill summary sits above the service history,
 *  which is what the vehicle screen is for. */
export const RECENT_FILLS = 3;

/** The three services that make up most of what anyone ever records;
 *  everything else is behind the full form, which these chips open with the
 *  type already chosen. */
export const QUICK_LOG = ["Oil Change", "Tire Rotation", "Brake Inspection"];

/** "2019 Mazda CX-5", or as much of it as the owner gave. */
export function vehicleSpec(
  vehicle: { year?: number; make?: string; model?: string } | null | undefined,
): string {
  return [vehicle?.year, vehicle?.make, vehicle?.model].filter(Boolean).join(" ");
}

/**
 * A soft delete with an undo window: the row goes at once, and the undo
 * banner (keyed by `undoId`) stays for `UNDO_WINDOW_MS`.
 */
export function useUndoableDelete({
  remove,
  restore,
  refresh,
}: {
  remove: (id: string) => void;
  restore: (id: string) => void;
  refresh: () => void;
}) {
  const [undoId, setUndoId] = useState<string | null>(null);
  const undoTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(
    () => () => {
      if (undoTimer.current) clearTimeout(undoTimer.current);
    },
    [],
  );

  function onDelete(id: string) {
    remove(id);
    refresh();
    setUndoId(id);
    if (undoTimer.current) clearTimeout(undoTimer.current);
    undoTimer.current = setTimeout(() => setUndoId(null), UNDO_WINDOW_MS);
  }

  function onUndo() {
    if (!undoId) return;
    restore(undoId);
    if (undoTimer.current) clearTimeout(undoTimer.current);
    setUndoId(null);
    refresh();
  }

  return { undoId, onDelete, onUndo };
}

/**
 * The one action that takes a whole history out of the app at once, so it
 * asks by name and the destructive choice is never the default button —
 * wherever it is started from (vehicle screen, garage swipe), in either arm.
 * The row is tombstoned, not dropped, so the records stay in the CSV export.
 */
export function confirmDeleteVehicle(vehicle: Vehicle, onDeleted: () => void) {
  Alert.alert(t("vehicle.delete.title", { name: vehicle.name }), t("vehicle.delete.body"), [
    { text: t("vehicle.delete.cancel"), style: "cancel" },
    {
      text: t("vehicle.delete.confirm"),
      style: "destructive",
      onPress: () => {
        softDeleteVehicle(vehicle.id);
        onDeleted();
      },
    },
  ]);
}

/**
 * Leaving the screen of a vehicle that was just deleted. Back to the garage
 * already underneath when there is one; `replace("/")` from there stacked a
 * second garage on top of the first. A deep link with nothing beneath still
 * replaces, since the hidden vehicle's screen would render empty.
 */
export function leaveDeletedVehicle(router: Router) {
  if (router.canGoBack()) router.back();
  else router.replace("/");
}

/**
 * Adding a vehicle: the paywall before the form, never after — making someone
 * fill in a form and then telling them it costs money is the worst version of
 * this moment. The full-screen paywall route can leave without an answer (a
 * navigation reset, an unmount), so a rejection is shown as the store being
 * unreachable rather than thrown.
 */
export async function addVehicle(
  vehicleCount: number,
  router: Router,
  setMsg: (msg: string) => void,
) {
  if (vehicleCount >= 1) {
    try {
      if (!(await presentPaywall("add_vehicle"))) return;
    } catch {
      setMsg(t("garage.storeUnreachable"));
      return;
    }
  }
  setMsg("");
  router.push("/vehicle/new");
}

/**
 * `home_first_view`, once per session (a ref, because `useFocusEffect` re-runs
 * on every return to the screen). The garage is read at fire time so the event
 * carries what the user is looking at: an empty garage means something went
 * wrong upstream of it. Paired with `first_core_action`, it is what says
 * onboarding produced a user rather than a completion.
 */
export function useHomeFirstView() {
  const reported = useRef(false);
  useFocusEffect(
    useCallback(() => {
      if (reported.current) return;
      reported.current = true;
      track("home_first_view", {
        vehicles: listVehicles().length,
        onboarded: isOnboarded(),
      });
    }, []),
  );
}

/** `first_core_action` for a log start; `source` names the control. */
export function trackLogStart(source: string) {
  track("first_core_action", { source, action: "log_service" });
}
