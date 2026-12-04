import { afterEach, describe, expect, it, vi } from 'vitest';
import { fetchCoveringDesigns } from '../src/storage/loader';
import { runtimeCaching } from '../scripts/pwa-caching.mjs';

describe('fetchCoveringDesigns versioned URL (Story 6.4)', () => {
  afterEach(() => vi.unstubAllGlobals());

  const capture = async (call: () => Promise<unknown>) => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ designs: [] }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await call();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    return String((fetchMock.mock.calls[0] as unknown[])[0]);
  };

  it('appends ?v=<hash> when a hash is given, and the URL hits the CacheFirst tier', async () => {
    const url = await capture(() => fetchCoveringDesigns(6, 'abc'));
    expect(url.endsWith('data/covering/k6.json?v=abc')).toBe(true);
    const u = new URL(url, 'https://example.test');
    const rule = runtimeCaching.find((r) => r.urlPattern({ url: u, request: { mode: 'cors' } }));
    expect(rule?.handler).toBe('CacheFirst');
  });

  it('requests the plain table URL without a hash', async () => {
    const url = await capture(() => fetchCoveringDesigns(6));
    expect(url.endsWith('data/covering/k6.json')).toBe(true);
    expect(url).not.toContain('?');
  });
});
