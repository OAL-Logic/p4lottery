#!/usr/bin/env node
/**
 * Verify the production build: 56 prerendered routes, HTTP 200 under "/" and "/<repo>/",
 * output below 50 MB, no hash router, no external font or telemetry hosts,
 * 5 locale `hreflang` alternates plus `x-default` on every route, and a precache list limited to
 * `PRECACHE_GLOBS` (plus `manifest.webmanifest`).
 * The Pages artifact is the whole published site, so the 50 MB gate also keeps the site below 1 GB.
 */
import { createServer } from 'node:http';
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { extname, join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { PRECACHE_GLOBS } from './pwa-caching.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const dist = resolve(root, process.env.DIST_DIR ?? 'dist');
const base = (process.env.VITE_BASE ?? '/').replace(/\/?$/, '/');
const MAX_BYTES = 50 * 1024 * 1024;
const LOCALES = ['en-US', 'pt-BR', 'es', 'fr', 'de'];

// Minimal glob to RegExp (`**/`, `*`, `{a,b}`). Enough for PRECACHE_GLOBS.
const globToRegExp = (g) => {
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
const PRECACHE_RES = PRECACHE_GLOBS.map(globToRegExp);

const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
const files = walk(dist);
const total = files.reduce((a, f) => a + statSync(f).size, 0);
const routes = files.filter((f) => f.endsWith('index.html')).map((f) => f.slice(dist.length + 1).replace(/index\.html$/, ''));
const problems = [];
if (routes.length !== 56) problems.push(`expected 56 index.html routes, found ${routes.length}`);
if (total > MAX_BYTES) problems.push(`output ${total} bytes exceeds 50 MB`);
if (existsSync(join(dist, '404.html'))) problems.push('404.html SPA fallback must not exist');

// PWA tiers: precache only PRECACHE_GLOBS (+ manifest.webmanifest); runtime tiers present.
const swPath = join(dist, 'sw.js');
if (!existsSync(swPath)) problems.push('sw.js is missing');
else {
  const sw = readFileSync(swPath, 'utf-8');
  const list = sw.match(/precacheAndRoute\(\s*(\[[^\]]*\])/);
  if (!list) problems.push('sw.js: precache list not found');
  else {
    const urls = [...list[1].matchAll(/url:\s*"([^"]+)"/g)].map((m) => m[1]);
    if (!urls.length) problems.push('sw.js: precache list is empty');
    for (const u of urls) if (u !== 'manifest.webmanifest' && !PRECACHE_RES.some((re) => re.test(u))) problems.push(`sw.js: precache entry ${u} is outside PRECACHE_GLOBS`);
  }
  for (const h of ['NetworkFirst', 'CacheFirst']) if (!sw.includes(h)) problems.push(`sw.js: missing ${h} runtime tier`);
}

const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png', '.svg': 'image/svg+xml' };
const server = createServer((req, res) => {
  const url = decodeURIComponent((req.url ?? '/').split('?')[0]);
  if (!url.startsWith(base)) {
    res.writeHead(404).end();
    return;
  }
  let p = join(dist, url.slice(base.length));
  if (existsSync(p) && statSync(p).isDirectory()) p = join(p, 'index.html');
  if (!existsSync(p)) {
    res.writeHead(404).end();
    return;
  }
  res.writeHead(200, { 'content-type': types[extname(p)] ?? 'application/octet-stream' }).end(readFileSync(p));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
for (const r of routes) {
  const res = await fetch(`http://127.0.0.1:${port}${base}${r}`);
  if (res.status !== 200) problems.push(`${base}${r} returned ${res.status}`);
  else {
    const html = await res.text();
    if (!html.includes('<html lang="') || !html.includes('dir="')) problems.push(`${r}: missing lang/dir`);
    if (r && !html.includes('id="p4-boot"')) problems.push(`${r}: missing boot payload`);
    const langs = new Set([...html.matchAll(/<link\b[^>]*rel="alternate"[^>]*hreflang="([^"]+)"/g)].map((m) => m[1]));
    for (const l of [...LOCALES, 'x-default']) if (!langs.has(l)) problems.push(`${r || '/'}: missing hreflang ${l}`);
    // every root-relative asset link must carry the base
    for (const m of html.matchAll(/(?:href|src)="(\/[^"#?]*)"/g)) if (!m[1].startsWith(base)) problems.push(`${r}: link ${m[1]} ignores base ${base}`);
    // canonical / hreflang alternates are absolute by design when SITE_ORIGIN is set; match the whole <link> tag
    const nonResourceLinks = new Set();
    for (const t of html.matchAll(/<link\b[^>]*>/g)) if (/rel="(canonical|alternate)"/.test(t[0])) for (const u of t[0].matchAll(/href="([^"]+)"/g)) nonResourceLinks.add(u[1]);
    for (const m of html.matchAll(/(?:href|src)="(https?:\/\/[^"]+)"/g)) if (!/^https?:\/\/(localhost|127\.0\.0\.1)/.test(m[1]) && !nonResourceLinks.has(m[1])) problems.push(`${r}: external resource ${m[1]}`);
  }
}
// assets referenced from the home route must resolve under the base
const home = await (await fetch(`http://127.0.0.1:${port}${base}en-US/us-powerball/`)).text();
let homeCss = '';
for (const m of home.matchAll(/(?:href|src)="(\/[^"#?]*\.(?:js|css|png|svg))"/g)) {
  const res = await fetch(`http://127.0.0.1:${port}${m[1]}`);
  if (res.status !== 200) problems.push(`asset ${m[1]} returned ${res.status}`);
  else if (m[1].endsWith('.css')) homeCss += await res.text();
}
// tokens.css must reach the shipped bundle: design tokens and self-hosted fonts
for (const needle of ['--surface-base:', '@font-face']) if (!homeCss.includes(needle)) problems.push(`home CSS is missing ${needle}`);
server.close();
console.log(`verify-dist: ${routes.length} routes, ${(total / 1048576).toFixed(2)} MB, base ${base}`);
if (problems.length) {
  console.error(problems.slice(0, 30).join('\n'));
  process.exit(1);
}
