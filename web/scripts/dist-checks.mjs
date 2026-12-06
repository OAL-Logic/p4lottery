/**
 * Pure build-output checks shared by `verify-dist.mjs` and the unit tests.
 * No file or network access: callers pass file contents.
 */

/** Minimal glob to RegExp (`**` + `/`, `*`, `{a,b}`). Enough for PRECACHE_GLOBS. */
export const globToRegExp = (g) => {
  let re = '';
  for (let i = 0; i < g.length; i++) {
    const c = g[i];
    if (g.startsWith('**/', i)) {
      re += '(?:.*/)?';
      i += 2;
    } else if (c === '*') re += '[^/]*';
    else if (c === '{') {
      const end = g.indexOf('}', i);
      re += `(?:${g.slice(i + 1, end).split(',').map((x) => x.replace(/[.+^$()|[\]\\]/g, '\\$&')).join('|')})`;
      i = end;
    } else re += c.replace(/[.+?^$()|[\]\\]/g, '\\$&');
  }
  return new RegExp(`^${re}$`);
};

/**
 * Check the generated service worker (`sw.js` text) against the precache globs.
 * Returns a list of problems. An empty list means the worker is sound.
 *
 * - The precache holds only `globs` entries (plus `manifest.webmanifest`).
 * - The precache holds a `.woff2` font, the worker chunk and a DrawRulesV1 file.
 * - The runtime tiers exist: `NetworkFirst`, `CacheFirst`, `p4-draws`, `p4-covering`, `p4-pages`.
 * - `clientsClaim` is present, so the first session is cached too.
 */
export function checkServiceWorker(sw, globs) {
  const problems = [];
  const res = globs.map(globToRegExp);
  const list = sw.match(/precacheAndRoute\(\s*(\[[^\]]*\])/);
  if (!list) problems.push('sw.js: precache list not found');
  else {
    const urls = [...list[1].matchAll(/url:\s*"([^"]+)"/g)].map((m) => m[1]);
    if (!urls.length) problems.push('sw.js: precache list is empty');
    for (const u of urls) if (u !== 'manifest.webmanifest' && !res.some((re) => re.test(u))) problems.push(`sw.js: precache entry ${u} is outside PRECACHE_GLOBS`);
    if (!urls.some((u) => u.endsWith('.woff2'))) problems.push('sw.js: precache holds no .woff2 font');
    if (!urls.some((u) => /(^|\/)worker-[^/]*\.js$/.test(u))) problems.push('sw.js: precache holds no worker chunk');
    if (!urls.some((u) => /^data\/rules\/[^/]+\.json$/.test(u))) problems.push('sw.js: precache holds no DrawRulesV1 rules file');
  }
  for (const h of ['NetworkFirst', 'CacheFirst']) if (!sw.includes(h)) problems.push(`sw.js: missing ${h} runtime tier`);
  for (const c of ['p4-draws', 'p4-covering', 'p4-pages']) if (!sw.includes(c)) problems.push(`sw.js: missing ${c} cache`);
  if (!sw.includes('clientsClaim')) problems.push('sw.js: missing clientsClaim');
  return problems;
}
