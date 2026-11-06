type Listener = () => void;

const listeners = new Set<Listener>();
let pending = false;

/**
 * Called by every db function that writes rows the reminders or the widget
 * read. Writes made in the same tick (a catch-up filing six records, a delete
 * that rewinds the odometer) reach listeners once, after the last of them.
 */
export function dataChanged(): void {
  if (pending) return;
  pending = true;
  queueMicrotask(() => {
    pending = false;
    for (const listener of [...listeners]) listener();
  });
}

export function onDataChanged(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
