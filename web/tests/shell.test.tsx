import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { LAUNCH_SLUGS, TOOL_VIEWS, toUrlSlug, type DrawRulesV1 } from '../src/contracts';
import { createI18n, makeFormatter } from '../src/i18n';
import { render, buildCatalog } from '../src/ssg/entry-server';
import { listRoutes } from '../src/ssg/routes';
import { P4Storage } from '../src/storage';
import { FreshnessPill } from '../src/ui/App';
import { MOBILE_NAV, drawerControls, freshnessState, gameSwitchHref, groupCatalog, localeSwitchHref, regionLabel } from '../src/ui/shell';
import { publicJson } from './helpers';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const rulesBySlug: Record<string, DrawRulesV1> = Object.fromEntries(
  LAUNCH_SLUGS.map((s) => [s, publicJson<DrawRulesV1>(`rules/${toUrlSlug(s)}.json`)]),
);
const ARCHETYPES = ['br/mega-sena', 'br/lotofacil', 'us/powerball'] as const;
const DAY = 86400000;
const NOW = Date.parse('2026-12-04T12:00:00Z');
const daysAgo = (n: number) => new Date(NOW - n * DAY).toISOString().slice(0, 10);

describe('shell helpers (Story 6.2 I/O matrix)', () => {
  const catalog = buildCatalog(Object.values(rulesBySlug));

  it('groups the 10-game catalog into br, us, eu in first-seen order with Intl region labels', () => {
    expect(catalog.length).toBe(10);
    const groups = groupCatalog(catalog, 'de');
    expect(groups.map((g) => g.code)).toEqual(['br', 'us', 'eu']);
    const dn = new Intl.DisplayNames(['de'], { type: 'region' });
    expect(groups.map((g) => g.label)).toEqual([`${dn.of('BR')} (BR)`, `${dn.of('US')} (US)`, `${dn.of('EU')} (EU)`]);
    expect(groups.flatMap((g) => g.entries)).toHaveLength(10);
    // entry order inside each group follows the catalog
    for (const g of groups) expect(g.entries.map((e) => e.slug)).toEqual(catalog.filter((c) => c.jurisdiction === g.code).map((c) => c.slug));
  });

  it('falls back to the upper-case code for unknown or invalid regions', () => {
    expect(regionLabel('xq', 'en-US')).toBe('XQ');
    expect(regionLabel('zz', 'en-US')).toBe('ZZ');
    expect(regionLabel('1x', 'en-US')).toBe('1X');
    expect(regionLabel('br', 'not_a_locale!')).toBe('BR');
    expect(regionLabel('br', 'en-US')).toBe('Brazil (BR)');
  });

  it.each(ARCHETYPES)('%s: fresh, stale, offline and no-data states', (slug) => {
    const r = rulesBySlug[slug]!;
    expect(freshnessState(r, daysAgo(1), true, NOW)).toBe('fresh');
    expect(freshnessState(r, daysAgo(30), true, NOW)).toBe('stale');
    expect(freshnessState(r, daysAgo(1), false, NOW)).toBe('offline');
    expect(freshnessState(r, daysAgo(30), false, NOW)).toBe('offline');
    expect(freshnessState(r, null, true, NOW)).toBe('stale');
  });

  it('mobile bottom bar is exactly four tools', () => {
    expect(MOBILE_NAV).toEqual(['dashboard', 'xray', 'wheels', 'vault']);
  });

  it('drawer: Esc (native cancel then close) and link picks close it and return focus to the trigger', () => {
    let onClose = () => {};
    const dlg = {
      open: false,
      showModal: vi.fn(() => void (dlg.open = true)),
      close: vi.fn(() => {
        dlg.open = false;
        onClose(); // the browser fires `close` after close() and after Esc
      }),
      setAttribute: vi.fn(),
      removeAttribute: vi.fn(),
    };
    const trigger = { focus: vi.fn() };
    const states: boolean[] = [];
    const c = drawerControls(() => dlg, () => trigger, (o) => states.push(o));
    onClose = () => c.onClose();
    c.open();
    expect(dlg.showModal).toHaveBeenCalledOnce();
    expect(states).toEqual([true]);
    dlg.close(); // what the browser does on Esc
    expect(dlg.open).toBe(false);
    expect(states).toEqual([true, false]);
    expect(trigger.focus).toHaveBeenCalledOnce();
    c.open();
    c.close(); // a nav link pick or the close button
    expect(states).toEqual([true, false, true, false]);
    expect(trigger.focus).toHaveBeenCalledTimes(2);
    c.close(); // already closed: no-op
    expect(dlg.close).toHaveBeenCalledTimes(2);
    // no native dialog support: attribute fallback still closes and returns focus
    const bare = { open: false, setAttribute: vi.fn(() => void (bare.open = true)), removeAttribute: vi.fn(() => void (bare.open = false)) };
    const t2 = { focus: vi.fn() };
    const c2 = drawerControls(() => bare, () => t2, () => {});
    c2.open();
    expect(bare.setAttribute).toHaveBeenCalledWith('open', '');
    c2.close();
    expect(bare.open).toBe(false);
    expect(t2.focus).toHaveBeenCalledOnce();
  });

  it('locale switch keeps view and pack; game switch keeps view and drops the hash', () => {
    expect(localeSwitchHref('/p4lottery/', 'fr', 'us/powerball', '?view=odds', '#v1=abc')).toBe('/p4lottery/fr/us-powerball/?view=odds#v1=abc');
    expect(gameSwitchHref('/', 'de', 'br/lotomania', '?view=odds')).toBe('/de/br-lotomania/?view=odds');
  });
});

describe('shell SSR', () => {
  const gameRoutes = listRoutes().filter((r) => r.kind === 'game');

  it.each(['en-US', 'de', 'pt-BR'])('%s game routes render the grouped switcher, drawer and 4-item bottom bar', (loc) => {
    for (const slug of ARCHETYPES) {
      const route = gameRoutes.find((r) => r.locale === loc && r.slug === slug)!;
      const { html } = render(route, rulesBySlug);
      // grouped switcher: 3 optgroups, 10 options inside the switcher
      const sw = html.slice(html.indexOf('id="game-switcher"'), html.indexOf('</select>', html.indexOf('id="game-switcher"')));
      expect((sw.match(/<optgroup /g) ?? []).length).toBe(3);
      expect((sw.match(/<option /g) ?? []).length).toBe(10);
      // menu button wiring
      expect(html).toMatch(/aria-haspopup="dialog"/);
      expect(html).toMatch(/aria-controls="nav-drawer"/);
      expect(html).toMatch(/aria-expanded="false"/);
      // closed dialog with all 7 tool links and a preferences block
      const dlg = html.slice(html.indexOf('<dialog'), html.indexOf('</dialog>'));
      expect(dlg).toMatch(/^<dialog[^>]*id="nav-drawer"/);
      expect(dlg).not.toMatch(/^<dialog[^>]*\sopen/);
      expect(dlg).toContain('aria-labelledby="nav-drawer-title"');
      expect((dlg.match(/<a /g) ?? []).length).toBe(TOOL_VIEWS.length);
      expect(dlg).toContain('id="locale-switcher-drawer"');
      // bottom nav: exactly 4 links
      const bn = html.slice(html.lastIndexOf('<nav class="nav bottomNav"'));
      expect((bn.slice(0, bn.indexOf('</nav>')).match(/<a /g) ?? []).length).toBe(4);
      // signature and price numerals isolated LTR
      expect(html).toMatch(/data-testid="signature"><span dir="ltr">[^<]*·[^<]*<\/span> · <span dir="ltr">[^<]+<\/span>/);
      // SSR always renders the dashboard shell
      expect(html).toMatch(/aria-current="page"[^>]*>[^<]+<\/a>/);
      expect(html).toContain('href="?" class="navLink navLinkActive"');
    }
  });

  it.each(['fresh', 'stale', 'offline'] as const)('freshness pill (%s) has a dot, state text and LTR numerals', (state) => {
    const i18n = createI18n('pt-BR');
    const html = renderToString(
      <I18nextProvider i18n={i18n}>
        <FreshnessPill state={state} id={3001} date="2026-12-01" fmt={makeFormatter('pt-BR')} />
      </I18nextProvider>,
    );
    expect(html).toContain(`dot dot${state[0]!.toUpperCase()}${state.slice(1)}`);
    expect(html).toContain(`<span class="sr-only">${i18n.t(`fresh.state.${state}`)}</span>`);
    expect(html).toMatch(/<span dir="ltr" class="num pillProse">3001<\/span>/);
    expect(html).toMatch(/<time dir="ltr" class="num" dateTime="2026-12-01" title="[^"]+">2026-12-01<\/time>/);
  });
});

describe('shell CSS breakpoints', () => {
  const css = readFileSync(join(root, 'src/ui/ui.module.css'), 'utf-8');
  /** [media query or '', selector, body] for every rule, one level of @media. */
  const rules = (() => {
    const out: [string, string, string][] = [];
    const walk = (text: string, media: string) => {
      let i = 0;
      while (i < text.length) {
        const open = text.indexOf('{', i);
        if (open < 0) break;
        const head = text.slice(i, open).replace(/\/\*[\s\S]*?\*\//g, '').trim();
        let depth = 1;
        let j = open + 1;
        for (; j < text.length && depth; j++) {
          if (text[j] === '{') depth++;
          else if (text[j] === '}') depth--;
        }
        const body = text.slice(open + 1, j - 1);
        if (head.startsWith('@media')) walk(body, head.replace('@media', '').trim());
        else if (!head.startsWith('@keyframes')) for (const sel of head.split(',')) out.push([media, sel.trim(), body]);
        i = j;
      }
    };
    walk(css, '');
    return out;
  })();
  const where = (sel: string, decl: RegExp) => rules.filter(([, s, b]) => s === sel && decl.test(b)).map(([m]) => m);

  it('sidebar hides only below Desktop', () => {
    expect(where('.sidebar', /display:\s*none/)).toEqual(['(max-width: 1023px)']);
  });
  it('bottom bar shows only on Mobile, as 4 columns without horizontal scroll', () => {
    expect(where('.bottomNav', /display:\s*(grid|flex)/)).toEqual(['(max-width: 767px)']);
    expect(where('.bottomNav', /repeat\(4,/)).toEqual(['(max-width: 767px)']);
    expect(rules.filter(([, sel]) => sel.startsWith('.bottomNav')).map(([, , b]) => b).join('')).not.toMatch(/overflow(-x)?:\s*(auto|scroll)/);
  });
  it('drawer trigger hides at Desktop and drawer preferences show only on Mobile', () => {
    expect(where('.menuBtn', /display:\s*none/)).toEqual(['(min-width: 1024px)']);
    expect(where('.drawerPrefs', /display:\s*flex/)).toEqual(['(max-width: 767px)']);
    expect(where('.drawer', /inset-inline-start:\s*0/)).toEqual(['']);
  });
  it('drawer motion runs only without a reduced-motion preference', () => {
    expect(where('.drawer[open]', /animation:/)).toEqual(['(prefers-reduced-motion: no-preference)']);
  });
});

describe('locale switchers', () => {
  it('Settings builds the locale URL with localeSwitchHref (keeps view and #v1= pack)', () => {
    const src = readFileSync(join(root, 'src/ui/views/Settings.tsx'), 'utf-8');
    expect(src).toMatch(/localeSwitchHref\(baseUrl\(\), e\.target\.value, rules\.slug, window\.location\.search, window\.location\.hash\)/);
  });
});

describe('theme persistence (no FOUC)', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('pre-paint script reads p4_theme before the module script', () => {
    const html = readFileSync(join(root, 'index.html'), 'utf-8');
    const read = html.indexOf("localStorage.getItem('p4_theme')");
    expect(read).toBeGreaterThan(0);
    expect(read).toBeLessThan(html.indexOf('type="module"'));
    expect(read).toBeLessThan(html.indexOf('<body'));
  });

  it('setSettings mirrors the theme to localStorage.p4_theme', async () => {
    const store = new Map<string, string>();
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
    });
    const s = P4Storage.memory();
    await s.setSettings({ theme: 'dark' });
    expect(store.get('p4_theme')).toBe('dark');
    await s.setSettings({ theme: 'light' });
    expect(store.get('p4_theme')).toBe('light');
  });
});
