/**
 * Cooperative execution for long synchronous engine loops.
 * Engine functions are written as generators that `yield` at safe points. Sync callers drain them;
 * the worker host drives them with macrotask yields so a CANCEL message can be processed.
 */
export type Steps<T> = Generator<void, T, void>;

/** Run to completion without yielding to the event loop. */
export function drain<T>(g: Steps<T>): T {
  for (;;) {
    const r = g.next();
    if (r.done) return r.value;
  }
}

export interface DriveHooks {
  shouldStop?: () => boolean;
  /** Awaited about every `sliceMs` so queued messages (CANCEL) can run. */
  yieldNow?: () => Promise<void>;
  sliceMs?: number;
  now?: () => number;
}

/** Run a step generator, yielding to the event loop every `sliceMs`. Returns `undefined` if stopped. */
export async function drive<T>(g: Steps<T>, hooks: DriveHooks = {}): Promise<T | undefined> {
  const now = hooks.now ?? (() => Date.now());
  const slice = hooks.sliceMs ?? 40;
  let last = now();
  for (;;) {
    if (hooks.shouldStop?.()) {
      g.return(undefined as never);
      return undefined;
    }
    const r = g.next();
    if (r.done) return r.value;
    if (now() - last >= slice) {
      await hooks.yieldNow?.();
      last = now();
    }
  }
}
