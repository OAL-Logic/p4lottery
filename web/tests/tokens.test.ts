import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const web = join(dirname(fileURLToPath(import.meta.url)), '..');
const repo = join(web, '..');
const stylesDir = join(web, 'src', 'styles');
const tokensCss = readFileSync(join(stylesDir, 'tokens.css'), 'utf-8');
const globalCss = readFileSync(join(stylesDir, 'global.css'), 'utf-8');
const indexHtml = readFileSync(join(web, 'index.html'), 'utf-8');

/** DESIGN.md `colors:` frontmatter keys whose CSS custom property has another name. */
const CSS_NAME: Record<string, string> = { 'chart-band-p10-p90': 'chart-band' };

/** Parse the `colors:` map of the DESIGN.md YAML frontmatter (flat `key: '#hex'` lines). */
function designColors(): Record<string, string> {
  const md = readFileSync(join(repo, 'DESIGN.md'), 'utf-8').replace(/\r\n/g, '\n');
  const front = md.split('\n---\n')[0]!;
  const lines = front.split('\n');
  const start = lines.findIndex((l) => l === 'colors:');
  const out: Record<string, string> = {};
  for (const l of lines.slice(start + 1)) {
    if (/^\S/.test(l)) break;
    const m = /^\s+([a-z0-9-]+):\s*'?(#[0-9a-fA-F]{6})'?\s*$/.exec(l);
    if (m) out[m[1]!] = m[2]!.toLowerCase();
    else if (l.trim() && !l.trim().startsWith('#')) throw new Error(`unparsed DESIGN.md color line: ${l}`);
  }
  return out;
}

/** `--token: #hex` declarations in the block that starts at `marker` (brace-matched). */
function block(css: string, marker: string): Record<string, string> {
  const start = css.indexOf(marker);
  if (start < 0) throw new Error(`block not found: ${marker}`);
  const open = css.indexOf('{', start);
  let depth = 0;
  let end = open;
  for (let i = open; i < css.length; i++) {
    if (css[i] === '{') depth++;
    if (css[i] === '}' && --depth === 0) {
      end = i;
      break;
    }
  }
  const out: Record<string, string> = {};
  for (const m of css.slice(open, end).matchAll(/--([a-z0-9-]+):\s*(#[0-9a-f]{6})\b/gi)) out[m[1]!] = m[2]!.toLowerCase();
  return out;
}

const walk = (d: string): string[] =>
  readdirSync(d).flatMap((n) => {
    const p = join(d, n);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });

const colors = designColors();
const lightKeys = Object.keys(colors).filter((k) => !k.endsWith('-dark'));
const darkKeys = Object.keys(colors).filter((k) => k.endsWith('-dark'));
const light = block(tokensCss, ':root {');
const darkMedia = block(tokensCss, "@media (prefers-color-scheme: dark)");
const darkAttr = block(tokensCss, ":root[data-theme='dark']");

describe('DESIGN.md colors == tokens.css', () => {
  it('parses the DESIGN.md palette', () => {
    expect(lightKeys.length).toBeGreaterThanOrEqual(25);
    expect(darkKeys.length).toBe(lightKeys.length);
  });

  it.each(lightKeys)('Light %s', (k) => {
    expect(light[CSS_NAME[k] ?? k]).toBe(colors[k]);
  });

  it.each(darkKeys)('Dark %s (prefers-color-scheme and [data-theme=dark])', (k) => {
    const base = k.slice(0, -'-dark'.length);
    const name = CSS_NAME[base] ?? base;
    expect(darkMedia[name]).toBe(colors[k]);
    expect(darkAttr[name]).toBe(colors[k]);
  });

  it('global.css holds no token blocks or @font-face', () => {
    expect(globalCss).not.toMatch(/@font-face/);
    expect(globalCss).not.toMatch(/--surface-base\s*:/);
  });
});

describe('self-hosted fonts', () => {
  const urls = [...tokensCss.matchAll(/@font-face\s*{[^}]*}/g)].flatMap((m) => [...m[0].matchAll(/url\(\s*['"]?([^'")]+)['"]?\s*\)/g)].map((u) => u[1]!));

  it('every @font-face src is a same-origin .woff2 under src/assets/fonts', () => {
    expect(urls.length).toBeGreaterThan(0);
    const fontsDir = resolve(web, 'src', 'assets', 'fonts');
    for (const u of urls) {
      expect(u).toMatch(/\.woff2$/);
      const abs = resolve(stylesDir, u);
      expect(dirname(abs)).toBe(fontsDir);
      expect(existsSync(abs)).toBe(true);
    }
  });

  it('no remote URLs in CSS or font rules of index.html', () => {
    expect(tokensCss).not.toMatch(/https?:\/\//);
    expect(globalCss).not.toMatch(/https?:\/\//);
    expect(indexHtml).not.toMatch(/@import[^;]*https?:\/\//);
    expect(indexHtml).not.toMatch(/<link[^>]*(font|stylesheet)[^>]*https?:\/\//i);
    expect(indexHtml).not.toMatch(/<link[^>]*https?:\/\/[^>]*(font|stylesheet)/i);
    expect(indexHtml).not.toMatch(/@font-face[^}]*https?:\/\//);
  });
});

describe('CSS logical properties only', () => {
  const cssFiles = walk(join(web, 'src')).filter((f) => f.endsWith('.css'));
  it.each(cssFiles.map((f) => [f.slice(web.length + 1), f]))('%s has no physical left/right properties', (_rel, f) => {
    const css = readFileSync(f, 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '');
    expect(css).not.toMatch(/\b(margin|padding|border)-(left|right)\b/);
    expect(css).not.toMatch(/(^|[\s;{])(left|right)\s*:/m);
    expect(css).not.toMatch(/\b(text-align|float|clear)\s*:\s*(left|right)\b/);
    expect(css).not.toMatch(/\bborder-(top|bottom)-(left|right)-radius\b/);
  });
});

describe('package.json policy', () => {
  const pkg = JSON.parse(readFileSync(join(web, 'package.json'), 'utf-8'));
  const deps = { ...pkg.dependencies, ...pkg.devDependencies, ...pkg.optionalDependencies, ...pkg.peerDependencies };

  it('has no bin entry (no competing CLI)', () => {
    expect(pkg.bin).toBeUndefined();
  });

  it('has no comlink, pyodide or playwright dependency (the e2e suite may use the @playwright/test dev dependency only)', () => {
    const e2eTooling = new Set(['@playwright/test']);
    for (const name of Object.keys({ ...pkg.dependencies, ...pkg.optionalDependencies, ...pkg.peerDependencies })) expect(name).not.toMatch(/comlink|pyodide|playwright/i);
    for (const name of Object.keys(deps)) if (!e2eTooling.has(name)) expect(name).not.toMatch(/comlink|pyodide|playwright/i);
  });

  it('no Playwright code in web/src', () => {
    const files = walk(join(web, 'src')).filter((f) => /\.(ts|tsx|mjs)$/.test(f));
    for (const f of files) expect(readFileSync(f, 'utf-8'), f).not.toMatch(/playwright/i);
  });

  it('pins TypeScript 5.x and Vitest 4.x', () => {
    expect(deps.typescript).toMatch(/^[~^]?5\./);
    expect(deps.vitest).toMatch(/^[~^]?4\./);
  });
});
