/**
 * Service worker registration and first-page cache warm-up (Story 9.3).
 *
 * The service worker does not control the first navigation of a visit, so the Workbox navigation tier never
 * sees that page. `warmPageCache` puts the current page into the `p4-pages` cache by hand, which keeps an
 * immediate offline reload working. `clientsClaim` (vite config) makes later fetches of the same session
 * flow through the worker.
 */

/** Must equal the navigation tier `cacheName` in `scripts/pwa-caching.mjs`. */
export const PAGES_CACHE = 'p4-pages';

export interface WarmEnv {
  caches?: Pick<CacheStorage, 'open'>;
  location?: Pick<Location, 'origin' | 'pathname'>;
}

/** Cache the current page URL without search and hash. Never throws. */
export async function warmPageCache(env: WarmEnv = {}): Promise<void> {
  try {
    const store = env.caches ?? (typeof caches === 'undefined' ? undefined : caches);
    const loc = env.location ?? (typeof location === 'undefined' ? undefined : location);
    if (!store || !loc) return;
    const cache = await store.open(PAGES_CACHE);
    await cache.add(loc.origin + loc.pathname);
  } catch {
    // offline, quota or an unsupported browser: the page still works, only the offline reload is lost
  }
}

type RegisterSW = (opts: { onNeedRefresh: () => void }) => (reload?: boolean) => Promise<void> | void;

export interface PwaEnv extends WarmEnv {
  navigator?: { serviceWorker?: { ready: Promise<unknown> } };
  /** Production builds only. Dev servers never register a worker. */
  prod?: boolean;
  /** Loads `registerSW` (the `virtual:pwa-register` module in the app). */
  load?: () => Promise<{ registerSW: RegisterSW }>;
}

/** Register the worker (prompt-based update) and warm the page cache. Never throws. */
export async function registerPwa(env: PwaEnv = {}): Promise<void> {
  try {
    const nav = env.navigator ?? (typeof navigator === 'undefined' ? undefined : navigator);
    const prod = env.prod ?? import.meta.env.PROD;
    if (!prod || !nav || !('serviceWorker' in nav) || !nav.serviceWorker) return;
    const load = env.load ?? (() => import('virtual:pwa-register') as Promise<{ registerSW: RegisterSW }>);
    const { registerSW } = await load();
    const update = registerSW({
      onNeedRefresh() {
        window.dispatchEvent(new Event('p4:sw-update'));
      },
    });
    (window as unknown as { __p4UpdateSW?: (r: boolean) => void }).__p4UpdateSW = (r) => void update(r);
    await nav.serviceWorker.ready;
    await warmPageCache(env);
  } catch {
    // registration is an enhancement: stay silent
  }
}
