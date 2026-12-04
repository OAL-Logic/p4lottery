/**
 * PWA caching tiers (single source for `vite.config.ts` and `tests/pwa.test.ts`).
 *
 * Workbox serializes each `urlPattern` function into `sw.js`. Each function must use only its
 * arguments: no imported helpers, no closure variables.
 */

/** Tier 1: precache only the app shell (JS, CSS), self-hosted fonts and DrawRulesV1. */
export const PRECACHE_GLOBS = ['assets/**/*.{js,css,woff2}', 'data/rules/*.json'];

/** Runtime tiers. Workbox uses the first rule that matches. */
export const runtimeCaching = [
  // Tier 3: versioned covering-design tables (`k<k>.json?v=<hash>`). The hash changes with the content.
  {
    urlPattern: ({ url }) => /\/data\/covering\/k\d+\.json$/.test(url.pathname) && url.searchParams.has('v'),
    handler: 'CacheFirst',
    options: { cacheName: 'p4-covering', expiration: { maxEntries: 24 } },
  },
  // Mutable covering files (`index.json`, unversioned tables). Network first, then cache.
  // Same cache as tier 3, so entries stored by the previous service worker stay reachable offline.
  {
    urlPattern: ({ url }) => url.pathname.includes('/data/covering/'),
    handler: 'NetworkFirst',
    options: { cacheName: 'p4-covering', networkTimeoutSeconds: 4, expiration: { maxEntries: 24 } },
  },
  // Tier 2: mutable draw snapshots. Network first, then cache.
  {
    urlPattern: ({ url }) => url.pathname.includes('/data/draws/'),
    handler: 'NetworkFirst',
    options: { cacheName: 'p4-draws', networkTimeoutSeconds: 4 },
  },
  // Prerendered routes keep working offline after the first visit.
  {
    urlPattern: ({ request }) => request.mode === 'navigate',
    handler: 'NetworkFirst',
    options: { cacheName: 'p4-pages', networkTimeoutSeconds: 3, expiration: { maxEntries: 60 }, matchOptions: { ignoreSearch: true } },
  },
];
