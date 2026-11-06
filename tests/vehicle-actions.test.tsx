const mockTrack = jest.fn();
jest.mock("../src/analytics", () => ({ track: (...args: unknown[]) => mockTrack(...args) }));

const mockPaywall = jest.fn();
jest.mock("../src/purchases", () => ({ presentPaywall: (...a: unknown[]) => mockPaywall(...a) }));
jest.mock("../src/db/vehicles", () => ({ listVehicles: () => [], softDeleteVehicle: () => {} }));
jest.mock("../src/onboarding", () => ({ isOnboarded: () => true }));
jest.mock("expo-router", () => ({ useFocusEffect: () => {} }));

import { addVehicle, trackLogStart, vehicleSpec } from "../src/vehicles/actions";
import { t } from "../src/i18n";

const router = () => {
  const pushed: string[] = [];
  return { pushed, r: { push: (p: string) => pushed.push(p) } as never };
};

describe("vehicle actions shared by both app_design arms", () => {
  beforeEach(() => {
    mockTrack.mockReset();
    mockPaywall.mockReset();
  });

  it("names a vehicle by whatever of year, make and model it has", () => {
    expect(vehicleSpec({ year: 2019, make: "Mazda", model: "CX-5" })).toBe("2019 Mazda CX-5");
    expect(vehicleSpec({ make: "Mazda" })).toBe("Mazda");
    expect(vehicleSpec(null)).toBe("");
  });

  it("sends first_core_action with the arm's source", () => {
    trackLogStart("garage_quick");
    expect(mockTrack).toHaveBeenCalledWith("first_core_action", {
      source: "garage_quick",
      action: "log_service",
    });
  });

  it("goes straight to the form for the first vehicle", async () => {
    const { pushed, r } = router();
    const setMsg = jest.fn();
    await addVehicle(0, r, setMsg);
    expect(mockPaywall).not.toHaveBeenCalled();
    expect(pushed).toEqual(["/vehicle/new"]);
    expect(setMsg).toHaveBeenCalledWith("");
  });

  it("asks the paywall before the form for a second vehicle", async () => {
    const { pushed, r } = router();
    mockPaywall.mockResolvedValueOnce(false);
    await addVehicle(1, r, jest.fn());
    expect(mockPaywall).toHaveBeenCalledWith("add_vehicle");
    expect(pushed).toEqual([]);
  });

  it("says the store is unreachable when the paywall rejects", async () => {
    const { pushed, r } = router();
    const setMsg = jest.fn();
    mockPaywall.mockRejectedValueOnce(new Error("gone"));
    await addVehicle(2, r, setMsg);
    expect(setMsg).toHaveBeenCalledWith(t("garage.storeUnreachable"));
    expect(pushed).toEqual([]);
  });
});
