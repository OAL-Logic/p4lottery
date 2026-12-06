import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it } from 'vitest';
import { LAUNCH_LOCALES, LAUNCH_SLUGS, fromUrlSlug, toUrlSlug, type DrawRulesV1 } from '../src/contracts';
import { RESOURCES, createI18n, disclaimerKeys, localeDir, makeFormatter, resolveLocale } from '../src/i18n';
import { listRoutes } from '../src/ssg/routes';
import { render } from '../src/ssg/entry-server';
import { GameProvider } from '../src/ui/GameContext';
import { PrintSlips } from '../src/ui/components';
import XRay from '../src/ui/views/XRay';
import Wheels from '../src/ui/views/Wheels';
import { publicJson } from './helpers';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const rulesBySlug: Record<string, DrawRulesV1> = Object.fromEntries(
  LAUNCH_SLUGS.map((s) => [s, publicJson<DrawRulesV1>(`rules/${toUrlSlug(s)}.json`)]),
);

const decode = (h: string) => h.replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
const walk = (d: string): string[] =>
  readdirSync(d).flatMap((n) => {
    const p = join(d, n);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
const srcFiles = walk(join(root, 'src')).filter((f) => /\.(tsx?|css|json|mjs)$/.test(f));

describe('routes (AD-5)', () => {
  const routes = listRoutes();
  it('lists exactly 56 unique routes: root, 5 hubs, 50 games', () => {
    expect(routes.length).toBe(56);
    expect(new Set(routes.map((r) => r.path)).size).toBe(56);
    expect(routes.filter((r) => r.kind === 'root').length).toBe(1);
    expect(routes.filter((r) => r.kind === 'hub').length).toBe(5);
    expect(routes.filter((r) => r.kind === 'game').length).toBe(50);
  });
  it('every game route maps back to a registered adapter and a rules file', () => {
    for (const r of routes.filter((x) => x.kind === 'game')) {
      const seg = r.path.split('/')[1]!;
      expect(fromUrlSlug(seg)).toBe(r.slug);
      expect(existsSync(join(root, 'public/data/rules', `${seg}.json`))).toBe(true);
    }
  });
  it('prerenders every route with localized lang, dir, disclaimers and the equal-probability notice', () => {
    for (const r of routes) {
      const out = render(r, rulesBySlug);
      expect(out.lang).toBe(r.locale ?? 'en-US');
      expect(out.dir).toBe('ltr');
      expect(out.html.length).toBeGreaterThan(500);
      expect(out.html).toContain('data-testid="disclaimers"');
      expect(out.html).not.toMatch(/href="https?:/);
      if (r.kind === 'game') {
        const t = createI18n(r.locale!).t;
        const text = decode(out.html);
        expect(text).toContain(t('honesty.equal'));
        expect(text).toContain(t('disclaimers.base'));
        expect(out.title).toContain(rulesBySlug[r.slug!]!.displayName);
        expect(out.html).toContain(rulesBySlug[r.slug!]!.displayName);
      }
    }
  });
});

describe('i18n and Intl (CAP-7)', () => {
  const en = RESOURCES['en-US'].translation as Record<string, any>;
  const flat = (o: any, p = ''): Record<string, string> =>
    Object.entries(o).reduce((a, [k, v]) => (typeof v === 'object' ? { ...a, ...flat(v, `${p}${k}.`) } : { ...a, [`${p}${k}`]: String(v) }), {});
  const enFlat = flat(en);
  const REQUIRED = [
    'honesty.equal',
    'honesty.wheel',
    'honesty.noPrediction',
    'disclaimers.base',
    'disclaimers.br',
    'disclaimers.us',
    'disclaimers.eu',
    'fresh.lastSynced',
    'fresh.noDraws',
    'nav.dashboard',
    'nav.wheels',
    'top.language',
    'dash.h0',
    'xray.title',
    'wheels.title',
    'vault.itp',
    'settings.importError.TOO_LARGE',
    'settings.importError.TOO_MANY_ROWS',
    'settings.importError.NO_DRAWS',
    'settings.importError.STALE_CONTEST',
    'settings.importError.NOT_READY',
    'settings.importRejected',
    'settings.importMore',
  ];

  it.each(LAUNCH_LOCALES)('%s has no orphan keys, consistent placeholders and all required keys', (loc) => {
    const f = flat((RESOURCES as any)[loc].translation);
    for (const k of Object.keys(f)) {
      expect(enFlat[k], `orphan key ${k} in ${loc}`).toBeDefined();
      const ph = (s: string) => [...s.matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]).sort().join();
      expect(ph(f[k]!), `${loc}:${k}`).toBe(ph(enFlat[k]!));
    }
    for (const k of REQUIRED) expect(f[k], `${loc} misses ${k}`).toBeTruthy();
  });
  it('locale bundles ban hype and odds-improvement copy', () => {
    const bad = /(boost(s|ing)? (your )?odds|guaranteed win|ai prediction|hot win|never lose|aumenta(r)? suas chances|ganho garantido|garantizado|gagnant garanti|gewinn garantiert)/i;
    for (const loc of LAUNCH_LOCALES) for (const [k, v] of Object.entries(flat((RESOURCES as any)[loc].translation))) expect(v, `${loc}:${k}`).not.toMatch(bad);
  });
  it('disclaimers resolve by jurisdiction with a universal baseline', () => {
    expect(disclaimerKeys('br')).toEqual(['disclaimers.base', 'disclaimers.br']);
    expect(disclaimerKeys('us')).toEqual(['disclaimers.base', 'disclaimers.us']);
    expect(disclaimerKeys('eu')).toEqual(['disclaimers.base', 'disclaimers.eu']);
    expect(disclaimerKeys('zz')).toEqual(['disclaimers.base']);
  });
  it('formats numbers, currency and dates per locale tag', () => {
    expect(makeFormatter('en-US', 'USD').cur(2)).toBe('$2.00');
    expect(makeFormatter('pt-BR', 'BRL').cur(6)).toMatch(/R\$\s?6,00/);
    expect(makeFormatter('de', 'EUR').n(50063860)).toBe('50.063.860');
    expect(makeFormatter('fr', 'EUR').int('292201338')).toMatch(/292\s?201\s?338/);
    expect(makeFormatter('en-US').date('2026-12-01')).toBe('Dec 1, 2026');
    expect(makeFormatter('pt-BR').date('2026-12-01')).toMatch(/1 de dez\. de 2026/);
  });
  it('RTL plumbing flips direction for ar-SA and resolves locales', () => {
    expect(localeDir('ar-SA')).toBe('rtl');
    expect(localeDir('en-US')).toBe('ltr');
    expect(resolveLocale('pt')).toBe('pt-BR');
    expect(resolveLocale('de-AT')).toBe('de');
    expect(resolveLocale('ja')).toBe('en-US');
  });
  it('all stylesheets use CSS Logical Properties', () => {
    const css = srcFiles.filter((f) => f.endsWith('.css'));
    for (const f of css) {
      const text = readFileSync(f, 'utf-8');
      expect(text, relative(root, f)).not.toMatch(/(margin|padding|border)-(left|right)\b|(^|[\s;{])(left|right)\s*:|text-align:\s*(left|right)|float:\s*(left|right)/m);
    }
  });
});

describe('inline mathematical honesty (AD-8)', () => {
  const wrap = (el: React.ReactNode) => (
    <I18nextProvider i18n={createI18n('en-US')}>
      <GameProvider rules={rulesBySlug['us/powerball']!} locale="en-US">
        {el}
      </GameProvider>
    </I18nextProvider>
  );
  it('generator and filter controls render a non-dismissible equal-probability notice', () => {
    const html = renderToString(wrap(<XRay />));
    expect((html.match(/data-testid="honesty-equal"/g) ?? []).length).toBeGreaterThanOrEqual(2);
    expect(html).toContain('All combinations have equal probability');
    expect(html).not.toMatch(/aria-label="(close|dismiss)/i);
  });
  it('wheel lab renders the wheel honesty notice', () => {
    const html = renderToString(wrap(<Wheels />));
    expect(html).toContain('data-testid="honesty-wheel"');
    expect(html).toContain('do not change the odds of any single ticket');
  });
});

describe('print slips', () => {
  it('marks exactly the ticket numbers, zero-padded for Lotomania', () => {
    const rules = rulesBySlug['br/lotomania']!;
    const picks = Array.from({ length: 50 }, (_, i) => i * 2);
    const html = renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <PrintSlips tickets={[{ pools: [picks] }]} rules={rules} title="Lotomania" />
      </I18nextProvider>,
    );
    expect(html).toContain('print-only');
    expect(html).toContain('>00<');
    expect((html.match(/slipCellOn/g) ?? []).length).toBe(50);
  });
});

describe('forbidden features (non-goals)', () => {
  const code = srcFiles.filter((f) => /\.(tsx?|mjs)$/.test(f));
  it('has no wager, ad, affiliate, telemetry or hash-router code', () => {
    for (const f of code) {
      const text = readFileSync(f, 'utf-8');
      expect(text, relative(root, f)).not.toMatch(/HashRouter|SharedArrayBuffer|pyodide|playwright|googletag|adsbygoogle|gtag\(|google-analytics|affiliate|utm_|sentry|segment\.com/i);
    }
  });
  it('contains no external URLs in source', () => {
    for (const f of srcFiles) {
      const text = readFileSync(f, 'utf-8');
      expect(text, relative(root, f)).not.toMatch(/https?:\/\/(?!localhost|127\.0\.0\.1)/);
    }
  });
  it('UI and storage import the engine for types only (compute stays in the worker)', () => {
    for (const f of srcFiles.filter((p) => /src[\\/](ui|storage|i18n)[\\/]/.test(p) && /\.tsx?$/.test(p))) {
      const lines = readFileSync(f, 'utf-8').split('\n').filter((l) => /from '\.\.?\/(\.\.\/)?engine/.test(l));
      // Allowed value imports: O(1) pure arithmetic that is cheaper than a worker round trip.
      for (const l of lines) expect(l, relative(root, f)).toMatch(/^import type |^import \{ poolSizes \} from '\.\.\/\.\.\/engine\/odds';$|^import \{ taxEstimate \} from '\.\.\/\.\.\/engine\/tax';$/);
    }
  });
  it('workflows pin Pages deployment retention', () => {
    const wf = readFileSync(join(root, '..', '.github', 'workflows', 'web-pages.yml'), 'utf-8');
    expect(wf).toMatch(/retention-days:\s*1/);
    expect(wf).toMatch(/actions\/deploy-pages/);
    expect(wf).not.toMatch(/gh-pages/);
    const sync = readFileSync(join(root, '..', '.github', 'workflows', 'web-data-sync.yml'), 'utf-8');
    expect(sync).toMatch(/workflow_dispatch/);
    expect(sync).toMatch(/orphan/);
  });
});
