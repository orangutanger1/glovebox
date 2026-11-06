import { getState, setState } from "./state";

const resets: (() => void)[] = [];

/**
 * One `app_state` row, read once and then answered from memory.
 *
 * The unit, the currency and the language are read by every rendered row, and
 * a SQLite round trip per row is a cost the garage pays on every scroll. Each
 * has exactly one writer, and that writer goes through `set`, so the cache
 * cannot go stale while the app runs. `parse` turns the stored text (or a
 * missing row) into the value; a written value goes through it too.
 */
export function cachedSetting<T, W extends string = Extract<T, string>>(
  key: string,
  parse: (stored: string | null) => T
) {
  let cached: { value: T } | null = null;
  resets.push(() => (cached = null));
  return {
    get(): T {
      cached ??= { value: parse(getState(key)) };
      return cached.value;
    },
    set(value: W): void {
      setState(key, value);
      cached = { value: parse(value) };
    },
    /** Whether the row has been written at all, read from the table. */
    stored(): boolean {
      return getState(key) !== null;
    },
  };
}

/** Test seam: the caches outlive a database that a test rebuilds between cases. */
export function resetSettings(): void {
  for (const reset of resets) reset();
}
