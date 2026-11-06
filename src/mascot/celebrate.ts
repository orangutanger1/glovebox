import { useCallback, useState } from "react";

type Logged = { vehicleId: string; service: string };

/**
 * The one-shot "a service was just logged" signal.
 *
 * The log form saves and pops; the screen it pops back onto is the one that
 * shows the celebration, because that is where the mascot is. A module flag
 * rather than a route param: the form cannot know which screen is underneath
 * (Today, the Garage, or the vehicle), and whichever focuses first takes it.
 */
let pending: Logged | null = null;

export function markLogged(vehicleId: string, service: string): void {
  pending = { vehicleId, service };
}

/** Returns and clears the pending celebration. */
export function takeLogged(): Logged | null {
  const out = pending;
  pending = null;
  return out;
}

/** A screen's hold on the celebration: `take` on focus, `clear` when the
 *  logged moment is done. */
export function useLoggedMoment(): { logged: Logged | null; take: () => void; clear: () => void } {
  const [logged, setLogged] = useState<Logged | null>(null);
  const take = useCallback(() => {
    const next = takeLogged();
    if (next) setLogged(next);
  }, []);
  const clear = useCallback(() => setLogged(null), []);
  return { logged, take, clear };
}
