#!/usr/bin/env node
/**
 * Build-time prerender (Vite SSR + react-dom/server). Emits 56 real index.html files.
 * Reads the client template `<DIST_DIR>/index.html` and the SSR bundle `<SSR_DIR>/entry-server.js`.
 * It relies on real static files only (no 404.html fallback, no hash-based routing).
 */
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const dist = resolve(root, process.env.DIST_DIR ?? 'dist');
const ssrDir = resolve(root, process.env.SSR_DIR ?? 'dist-ssr');
const base = (process.env.VITE_BASE ?? '/').replace(/\/?$/, '/');
const SITE = process.env.SITE_ORIGIN ?? '';

const ssrFile = readdirSync(ssrDir).find((f) => /^entry-server\.(m?js)$/.test(f));
const { render, listRoutes, toUrlSlug } = await import(pathToFileURL(join(ssrDir, ssrFile)).href);
const template = readFileSync(join(dist, 'index.html'), 'utf-8');

const slugs = JSON.parse(readFileSync(join(root, 'public/data/rules/index.json'), 'utf-8')).slugs;
const rulesBySlug = Object.fromEntries(
  slugs.map((s) => [s, JSON.parse(readFileSync(join(root, 'public/data/rules', `${toUrlSlug(s)}.json`), 'utf-8'))]),
);

const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const LOCALES = ['en-US', 'pt-BR', 'es', 'fr', 'de'];

let count = 0;
for (const route of listRoutes()) {
  const r = render(route, rulesBySlug);
  const self = `${SITE}${base}${route.path}`;
  const alternates = [];
  if (route.kind === 'root') {
    // The root page links each locale hub; it is the x-default itself.
    for (const l of LOCALES) alternates.push(`<link rel="alternate" hreflang="${l}" href="${SITE}${base}${l}/" />`);
    alternates.push(`<link rel="alternate" hreflang="x-default" href="${SITE}${base}" />`);
  } else {
    const tail = route.slug ? `${toUrlSlug(route.slug)}/` : '';
    for (const l of LOCALES) alternates.push(`<link rel="alternate" hreflang="${l}" href="${SITE}${base}${l}/${tail}" />`);
    // Hubs share the root's cluster (x-default = root locale chooser); game routes default to en-US.
    const xDefault = route.kind === 'hub' ? `${SITE}${base}` : `${SITE}${base}en-US/${tail}`;
    alternates.push(`<link rel="alternate" hreflang="x-default" href="${xDefault}" />`);
  }
  const head = [
    `<title>${esc(r.title)}</title>`,
    `<meta name="description" content="${esc(r.description)}" />`,
    `<link rel="canonical" href="${self}" />`,
    `<meta property="og:title" content="${esc(r.title)}" />`,
    `<meta property="og:description" content="${esc(r.description)}" />`,
    `<meta property="og:locale" content="${r.lang.replace('-', '_')}" />`,
    ...alternates,
  ].join('\n    ');
  const boot = JSON.stringify(r.boot).replace(/</g, '\\u003c');
  const page = template
    .replace('__LANG__', r.lang)
    .replace('__DIR__', r.dir)
    .replace('<!--app-head-->', () => head)
    .replace('<!--app-html-->', () => r.html)
    .replace('<!--boot-json-->', () => boot);
  const out = join(dist, route.path, 'index.html');
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, page);
  count++;
}
console.log(`prerendered ${count} routes into ${dist} (base ${base})`);
