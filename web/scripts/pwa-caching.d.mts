import type { RuntimeCaching } from 'workbox-build';

export const PRECACHE_GLOBS: string[];
export const runtimeCaching: (RuntimeCaching & {
  urlPattern: (ctx: { url: URL; request: { mode: string } }) => boolean;
  handler: 'CacheFirst' | 'NetworkFirst';
  options: { cacheName: string; [k: string]: unknown };
})[];
