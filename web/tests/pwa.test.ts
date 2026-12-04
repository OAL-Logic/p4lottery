import { describe, expect, it } from 'vitest';
import { PRECACHE_GLOBS, runtimeCaching } from '../scripts/pwa-caching.mjs';

/** First matching rule wins, as in Workbox. */
const match = (href: string, mode = 'cors') => {
  const url = new URL(href);
  const rule = runtimeCaching.find((r) => r.urlPattern({ url, request: { mode } }));
  return rule ? { handler: rule.handler, cacheName: rule.options.cacheName } : null;
};

describe('PWA caching tiers (Story 6.4)', () => {
  for (const base of ['/', '/p4lottery/']) {
    const o = `https://example.test${base}`;
    describe(`base ${base}`, () => {
      it('versioned covering table -> CacheFirst', () => {
        expect(match(`${o}data/covering/k6.json?v=bf4b72db064e4382`)).toEqual({ handler: 'CacheFirst', cacheName: 'p4-covering' });
        expect(match(`${o}data/covering/k15.json?v=07e5828b8ccafff2`)?.handler).toBe('CacheFirst');
      });
      it('covering index -> NetworkFirst, never CacheFirst', () => {
        expect(match(`${o}data/covering/index.json`)?.handler).toBe('NetworkFirst');
        expect(match(`${o}data/covering/index.json?v=x`)?.handler).toBe('NetworkFirst');
      });
      it('unversioned covering table -> NetworkFirst', () => {
        expect(match(`${o}data/covering/k6.json`)?.handler).toBe('NetworkFirst');
      });
      it('draw snapshots -> NetworkFirst (p4-draws)', () => {
        for (const f of ['us-powerball', 'br-mega-sena', 'br-lotofacil']) expect(match(`${o}data/draws/${f}.json`)).toEqual({ handler: 'NetworkFirst', cacheName: 'p4-draws' });
      });
      it('navigation -> NetworkFirst (p4-pages)', () => {
        expect(match(`${o}en-US/us-powerball/?view=wheels`, 'navigate')).toEqual({ handler: 'NetworkFirst', cacheName: 'p4-pages' });
        expect(match(`${o}`, 'navigate')?.cacheName).toBe('p4-pages');
      });
      it('other assets fall through to the precache', () => {
        expect(match(`${o}assets/index-abc.js`)).toBeNull();
      });
    });
  }

  it('urlPattern functions are self-contained (Workbox serializes them)', () => {
    const inputs = [
      ['https://example.test/p4lottery/data/covering/k6.json?v=bf4b72db064e4382', 'cors'],
      ['https://example.test/p4lottery/data/covering/index.json', 'cors'],
      ['https://example.test/p4lottery/data/draws/us-powerball.json', 'cors'],
      ['https://example.test/p4lottery/en-US/', 'navigate'],
    ] as const;
    for (const r of runtimeCaching) {
      const fn = new Function(`return (${r.urlPattern.toString()})`)() as typeof r.urlPattern;
      for (const [href, mode] of inputs) {
        const ctx = () => ({ url: new URL(href), request: { mode } });
        expect(fn(ctx()), `${r.options.cacheName} ${href}`).toBe(r.urlPattern(ctx()));
      }
    }
  });

  it('PRECACHE_GLOBS holds only the shell, fonts and DrawRulesV1', () => {
    expect(PRECACHE_GLOBS).toEqual(['assets/**/*.{js,css,woff2}', 'data/rules/*.json']);
  });
});
