import 'fake-indexeddb/auto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isValidElement, type ReactElement, type ReactNode } from 'react';
import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { LAUNCH_LOCALES, type DrawRulesV1, type Ticket } from '../src/contracts';
import { RESOURCES, createI18n, makeFormatter } from '../src/i18n';
import { P4Storage, SchemaError, decodeUrlPack, encodeUrlPack, ticketPrice } from '../src/storage';
import { scanPii } from '../src/storage/pii';
import { PAGES_CACHE, registerPwa, warmPageCache } from '../src/pwa';
import { MAX_SLIPS, GameSlips, PrintSlips, normalizePaper, paperForLocale } from '../src/ui/components';
import { OfflineBanner, UpdateBanner } from '../src/ui/App';
import { PRECACHE_GLOBS, runtimeCaching } from '../scripts/pwa-caching.mjs';
import { checkServiceWorker } from '../scripts/dist-checks.mjs';
import { ARCHETYPES, loadFixture, publicJson } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));
const i18nOverride = vi.hoisted(() => ({ t: null as null | ((k: string) => string) }));
vi.mock('react-i18next', async (orig) => {
  const actual = await orig<typeof import('react-i18next')>();
  return { ...actual, useTranslation: (...a: Parameters<typeof actual.useTranslation>) => (i18nOverride.t ? ({ t: i18nOverride.t, i18n: {} } as never) : actual.useTranslation(...a)) };
});

import Vault, { REVOKE_DELAY_MS, saveBlob } from '../src/ui/views/Vault';

const here = dirname(fileURLToPath(import.meta.url));
const src = (rel: string) => readFileSync(join(here, '..', rel), 'utf-8');
const nums = (from: number, n: number) => Array.from({ length: n }, (_, i) => from + i);
const diaDeSorte = publicJson<DrawRulesV1>('rules/br-dia-de-sorte.json');

const withI18n = (el: ReactNode, locale = 'en-US') => renderToString(<I18nextProvider i18n={createI18n(locale)}>{el}</I18nextProvider>).replace(/<!-- -->/g, '');

/** A ticket with `picks` main numbers, the minimum picks of each bonus pool and the first value of each categorical pool. */
function ticketOf(rules: DrawRulesV1, picks: number, from = rules.mainPool.min): Ticket {
  return {
    pools: [nums(from, picks), ...rules.bonusPools.map((b) => nums(b.min, b.minPick))],
    ...(rules.categoricalPools.length ? { attributes: Object.fromEntries(rules.categoricalPools.map((c) => [c.id, c.values[2]!.code])) } : {}),
  };
}
const cells = (html: string) => (html.match(/class="slipCell[ "]/g) ?? []).length;
const marked = (html: string) => (html.match(/slipCellOn/g) ?? []).length;
const slipsOf = (html: string) => html.split('data-testid="print-slip"').slice(1);

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
  i18nOverride.t = null;
});

describe('R3-1 slip content (five archetypes)', () => {
  const cases: [string, DrawRulesV1, number][] = [
    ...ARCHETYPES.map((n) => {
      const r = loadFixture(n).rules;
      return [n, r, r.mainPool.minPick] as [string, DrawRulesV1, number];
    }),
    ['br-dia-de-sorte', diaDeSorte, diaDeSorte.mainPool.minPick],
  ];
  it.each(cases)('%s: one slip per ticket, fixed cells, exactly the picks marked', (name, rules, picks) => {
    const tickets = [ticketOf(rules, picks), ticketOf(rules, picks, rules.mainPool.min + 1)];
    const html = withI18n(<PrintSlips tickets={tickets} rules={rules} title={rules.displayName} />);
    const slips = slipsOf(html);
    expect(slips.length, name).toBe(tickets.length);
    const poolCells = [rules.mainPool, ...rules.bonusPools].reduce((a, p) => a + (p.max - p.min + 1), 0) + rules.categoricalPools.reduce((a, c) => a + c.values.length, 0);
    const expectedMarks = tickets[0]!.pools.reduce((a, p) => a + p.length, 0) + rules.categoricalPools.length;
    for (const s of slips) {
      expect(cells(s), name).toBe(poolCells);
      expect(marked(s), name).toBe(expectedMarks);
      // main pool columns = min(boardCols, 10)
      expect(s.match(/--cols:(\d+)/)![1], name).toBe(String(Math.min(rules.boardCols, 10)));
    }
  });

  it('Lotomania prints 00 and marks 50 picks', () => {
    const rules = loadFixture('br-lotomania').rules;
    const html = withI18n(<PrintSlips tickets={[ticketOf(rules, 50)]} rules={rules} title="Lotomania" />);
    expect(html).toContain('>00<');
    expect(cells(html)).toBe(100);
    expect(marked(html)).toBe(50);
  });

  it('Powerball marks the bonus pool and Dia de Sorte marks the month', () => {
    const pb = loadFixture('us-powerball').rules;
    const tk: Ticket = { pools: [[1, 2, 3, 4, 5], [26]] };
    const html = withI18n(<PrintSlips tickets={[tk]} rules={pb} title="Powerball" />);
    expect(marked(html)).toBe(6);
    expect(html).toMatch(/slipCell slipCellOn">26</);
    expect(html).not.toMatch(/slipCell slipCellOn">27</);
    const dia = withI18n(<PrintSlips tickets={[{ pools: [nums(1, 7)], attributes: { month: 4 } }]} rules={diaDeSorte} title="Dia de Sorte" />);
    expect(marked(dia)).toBe(8);
    expect(dia).toMatch(/slipCell slipCellOn">4</);
  });
});

describe('R3-2 metadata', () => {
  const mega = loadFixture('br-mega-sena').rules;
  const render = (game: unknown, locale = 'en-US', tickets: Ticket[] = [ticketOf(mega, 7), ticketOf(mega, 6)]) => {
    const fmt = makeFormatter(locale, mega.currency);
    ctx.value = { rules: mega, fmt, locale, game, tickets };
    return { html: withI18n(<GameSlips />, locale), fmt, tickets };
  };

  it('shows game, slug, ticket n / N, real cost and the next contest id', () => {
    const { html, fmt, tickets } = render({ lastContestId: 3003 });
    expect(html).toContain(mega.displayName);
    expect(html).toContain(mega.slug);
    expect(html).toContain('Ticket 1 / 2');
    expect(html).toContain('Ticket 2 / 2');
    expect(html).toContain(`Cost: ${fmt.cur(7 * mega.ticketCost)}`);
    expect(html).toContain(`Cost: ${fmt.cur(mega.ticketCost)}`);
    expect(ticketPrice(mega, tickets[0]!)).toBe(7 * mega.ticketCost);
    expect(html).toContain('Next contest: 3004');
  });
  it('omits the contest line without a game', () => {
    const { html } = render(null);
    expect(html).not.toContain('Next contest');
    expect(html).toContain('Ticket 1 / 2');
  });
  it('translates the metadata', () => {
    expect(render({ lastContestId: 9 }, 'pt-BR').html).toContain('Bilhete 1 / 2');
  });
});

describe('R3-3 paper size', () => {
  const rules = loadFixture('us-powerball').rules;
  const tk = [ticketOf(rules, 5)];
  it('writes the matching @page size and falls back to A4', () => {
    expect(withI18n(<PrintSlips tickets={tk} rules={rules} title="x" paper="a4" />)).toContain('@page { size: A4;');
    expect(withI18n(<PrintSlips tickets={tk} rules={rules} title="x" paper="letter" />)).toContain('@page { size: Letter;');
    expect(withI18n(<PrintSlips tickets={tk} rules={rules} title="x" paper={'tabloid' as never} />)).toContain('@page { size: A4;');
    expect(withI18n(<PrintSlips tickets={tk} rules={rules} title="x" />)).toContain('@page { size: A4;');
    expect(normalizePaper('tabloid')).toBe('a4');
    expect(normalizePaper('letter')).toBe('letter');
  });
  it('defaults to Letter for en-US and A4 otherwise', () => {
    expect(paperForLocale('en-US')).toBe('letter');
    for (const l of ['pt-BR', 'es', 'fr', 'de', undefined]) expect(paperForLocale(l)).toBe('a4');
    const slips = (locale: string) => {
      ctx.value = { rules, fmt: makeFormatter(locale, rules.currency), locale, game: null, tickets: tk };
      return withI18n(<GameSlips />, locale);
    };
    expect(slips('en-US')).toContain('size: Letter');
    expect(slips('de')).toContain('size: A4');
  });
  it('the Vault paper switch overrides only the Vault; XRay and Wheels use the locale default', () => {
    ctx.value = { rules, fmt: makeFormatter('en-US', rules.currency), locale: 'en-US', storage: null, rpc: null, workerRev: null, game: null, tickets: tk, setTickets: () => undefined };
    const html = withI18n(<Vault />);
    expect(html).toContain('data-testid="paper-switch"');
    expect(html).toMatch(/aria-pressed="true"[^>]*>Letter</);
    expect(html).toMatch(/aria-pressed="false"[^>]*>A4</);
    for (const f of ['src/ui/views/XRay.tsx', 'src/ui/views/Wheels.tsx']) expect(src(f)).toContain('<GameSlips />');
    expect(src('src/ui/views/Vault.tsx')).toContain('<GameSlips paper={paper} />');
  });
});

describe('R3-4 many tickets', () => {
  const rules = loadFixture('br-mega-sena').rules;
  it('prints the first 200 slips and states "200 of 250"', () => {
    const html = withI18n(<PrintSlips tickets={Array.from({ length: 250 }, () => ticketOf(rules, 6))} rules={rules} title="x" />);
    expect(MAX_SLIPS).toBe(200);
    expect(slipsOf(html).length).toBe(200);
    expect(html).toContain('data-testid="print-truncated"');
    expect(html).toContain('200 of 250');
  });
  it('shows no note up to the cap', () => {
    const html = withI18n(<PrintSlips tickets={Array.from({ length: 200 }, () => ticketOf(rules, 6))} rules={rules} title="x" />);
    expect(slipsOf(html).length).toBe(200);
    expect(html).not.toContain('print-truncated');
  });
});

describe('R3-5 ink and isolation (print stylesheet)', () => {
  const css = src('src/styles/global.css');
  const mod = src('src/ui/ui.module.css');
  it('hides everything outside the slips with display: none and keeps the visibility fallback', () => {
    const print = css.slice(css.indexOf('@media print'));
    expect(print).toMatch(/:not\(:has\(\.print-only\)\):not\(\.print-only\):not\(\.print-only \*\)\s*\{\s*display:\s*none !important/);
    expect(print).toMatch(/body \*\s*\{\s*visibility:\s*hidden/);
    expect(print).toMatch(/\.print-only \*\s*\{\s*visibility:\s*visible/);
    expect(css).not.toMatch(/@page\s*\{[^}]*size:\s*A4/);
  });
  it('marks by border and weight, not by background', () => {
    const on = mod.match(/\.slipCellOn\s*\{([^}]*)\}/)![1]!;
    expect(on).toMatch(/border:\s*0\.8mm solid/);
    expect(on).toMatch(/font-weight:\s*700/);
    expect(on).not.toMatch(/background/);
    const cell = mod.match(/\.slipCell\s*\{([^}]*)\}/)![1]!;
    expect(cell).toMatch(/inline-size:\s*6\.5mm/);
    expect(cell).toMatch(/block-size:\s*6\.5mm/);
    expect(cell).toMatch(/tabular-nums/);
    expect(cell).not.toMatch(/background/);
  });
});

describe('R4-1 warm first page', () => {
  it('adds the page URL without search and hash to p4-pages', async () => {
    const added: string[] = [];
    const opened: string[] = [];
    const fake = { open: async (n: string) => (opened.push(n), { add: async (u: string) => void added.push(u) } as never) };
    const href = new URL('https://example.test/p4lottery/en-US/us-powerball/?view=odds#x');
    await warmPageCache({ caches: fake, location: { origin: href.origin, pathname: href.pathname } });
    expect(opened).toEqual(['p4-pages']);
    expect(added).toEqual(['https://example.test/p4lottery/en-US/us-powerball/']);
  });
  it('uses the cache name of the navigation tier', () => {
    const nav = runtimeCaching.find((r) => r.urlPattern({ url: new URL('https://x.test/a/'), request: { mode: 'navigate' } }));
    expect(nav?.options.cacheName).toBe(PAGES_CACHE);
  });
  it('never throws: no caches, open rejects, add rejects', async () => {
    const location = { origin: 'https://example.test', pathname: '/' };
    vi.stubGlobal('caches', undefined);
    await expect(warmPageCache({ location })).resolves.toBeUndefined();
    await expect(warmPageCache({ caches: { open: () => Promise.reject(new Error('quota')) }, location })).resolves.toBeUndefined();
    await expect(warmPageCache({ caches: { open: async () => ({ add: () => Promise.reject(new Error('offline')) }) as never }, location })).resolves.toBeUndefined();
  });
});

describe('R4-2 register', () => {
  const stubWindow = () => {
    const events: string[] = [];
    const win: Record<string, unknown> = { dispatchEvent: (e: Event) => (events.push(e.type), true) };
    vi.stubGlobal('window', win);
    return { win, events };
  };
  it('does nothing in dev, without serviceWorker or when loading throws', async () => {
    const load = vi.fn(async () => ({ registerSW: vi.fn(() => vi.fn()) }));
    await expect(registerPwa({ prod: false, navigator: { serviceWorker: { ready: Promise.resolve() } }, load })).resolves.toBeUndefined();
    await expect(registerPwa({ prod: true, navigator: {}, load })).resolves.toBeUndefined();
    expect(load).not.toHaveBeenCalled();
    await expect(registerPwa({ prod: true, navigator: { serviceWorker: { ready: Promise.resolve() } }, load: () => Promise.reject(new Error('x')) })).resolves.toBeUndefined();
    await expect(
      registerPwa({
        prod: true,
        navigator: { serviceWorker: { ready: Promise.resolve() } },
        load: async () => ({
          registerSW: () => {
            throw new Error('register failed');
          },
        }),
      }),
    ).resolves.toBeUndefined();
  });
  it('registers with a prompt, then warms the page cache after ready', async () => {
    const { win, events } = stubWindow();
    const order: string[] = [];
    let release!: () => void;
    const ready = new Promise<void>((r) => (release = r));
    let needRefresh!: () => void;
    const update = vi.fn();
    const added: string[] = [];
    const done = registerPwa({
      prod: true,
      navigator: { serviceWorker: { ready: ready.then(() => void order.push('ready')) } },
      load: async () => ({
        registerSW: (o) => {
          order.push('register');
          needRefresh = o.onNeedRefresh;
          return update;
        },
      }),
      caches: { open: async () => ({ add: async (u: string) => void (order.push('warm'), added.push(u)) }) as never },
      location: { origin: 'https://example.test', pathname: '/p4lottery/en-US/' },
    });
    await new Promise((r) => setTimeout(r, 10));
    expect(order).toEqual(['register']);
    release();
    await done;
    expect(order).toEqual(['register', 'ready', 'warm']);
    expect(added).toEqual(['https://example.test/p4lottery/en-US/']);
    needRefresh();
    expect(events).toEqual(['p4:sw-update']);
    (win.__p4UpdateSW as (r: boolean) => void)(true);
    expect(update).toHaveBeenCalledWith(true);
  });
});

describe('R4-3 offline banner', () => {
  it.each(LAUNCH_LOCALES)('%s: shows the offline copy with role status only while offline', (loc) => {
    const text = (RESOURCES as never as Record<string, { translation: { app: { offline: string } } }>)[loc]!.translation.app.offline;
    const off = withI18n(<OfflineBanner online={false} />, loc);
    expect(off).toContain(text);
    expect(off).toContain('role="status"');
    expect(withI18n(<OfflineBanner online />, loc)).toBe('');
  });
  it('en-US copy', () => {
    expect(withI18n(<OfflineBanner online={false} />)).toContain('Offline · Cached Archive Active');
  });
});

describe('R4-4 update prompt', () => {
  const find = (node: ReactNode, type: string): ReactElement<{ onClick?: () => void; children?: ReactNode }> | undefined => {
    if (Array.isArray(node)) return node.map((n) => find(n, type)).find(Boolean);
    if (!isValidElement(node)) return undefined;
    const el = node as ReactElement<{ children?: ReactNode }>;
    return el.type === type ? (el as never) : find(el.props.children, type);
  };
  it('has a Reload button that calls onReload, and never reloads by itself', () => {
    const onReload = vi.fn();
    i18nOverride.t = (k) => k;
    const tree = UpdateBanner({ onReload });
    expect(onReload).not.toHaveBeenCalled();
    const button = find(tree, 'button');
    expect(button).toBeDefined();
    button!.props.onClick!();
    expect(onReload).toHaveBeenCalledTimes(1);
    i18nOverride.t = null;
    const html = withI18n(<UpdateBanner onReload={onReload} />);
    expect(html).toContain('role="status"');
    expect(html).toContain('Reload');
    expect(onReload).toHaveBeenCalledTimes(1);
  });
});

describe('R4-5 build gate: checkServiceWorker', () => {
  const urls = ['assets/worker-AbC123.js', 'assets/index-1.js', 'assets/font-1.woff2', 'data/rules/us-powerball.json', 'manifest.webmanifest'];
  /** A synthetic `sw.js`. `drop` removes precache entries; `omit` removes a token from the whole text. */
  const make = (o: { drop?: string; omit?: string } = {}) => {
    const list = urls.filter((u) => !o.drop || !u.includes(o.drop)).map((u) => `{url:"${u}",revision:null}`);
    const sw = `importScripts("workbox-1.js");e.clientsClaim(),e.precacheAndRoute([${list.join(',')}],{}),new e.NetworkFirst({cacheName:"p4-draws"}),new e.CacheFirst({cacheName:"p4-covering"}),new e.NetworkFirst({cacheName:"p4-pages"});`;
    return o.omit ? sw.split(o.omit).join('') : sw;
  };
  it('accepts a sound worker', () => {
    expect(checkServiceWorker(make(), PRECACHE_GLOBS)).toEqual([]);
  });
  it.each([
    ['.woff2', '.woff2'],
    ['worker chunk', 'worker-'],
    ['rules file', 'data/rules'],
  ])('reports a precache without %s', (what, drop) => {
    const p = checkServiceWorker(make({ drop }), PRECACHE_GLOBS);
    expect(p).toHaveLength(1);
    expect(p[0]).toContain(what);
  });
  it.each(['p4-draws', 'p4-covering', 'p4-pages', 'clientsClaim'])('reports a worker without %s', (token) => {
    const p = checkServiceWorker(make({ omit: token }), PRECACHE_GLOBS);
    expect(p.some((x) => x.includes(token)), token).toBe(true);
  });
  it('reports entries outside the globs and a missing precache list', () => {
    expect(checkServiceWorker(make().replace('assets/index-1.js', 'secret/big.png'), PRECACHE_GLOBS).some((x) => x.includes('secret/big.png'))).toBe(true);
    expect(checkServiceWorker('clientsClaim NetworkFirst CacheFirst p4-draws p4-covering p4-pages', PRECACHE_GLOBS)).toEqual(['sw.js: precache list not found']);
  });
  it('keeps clientsClaim in the Workbox config and never skipWaiting', () => {
    const cfg = src('vite.config.ts');
    expect(cfg).toMatch(/clientsClaim:\s*true/);
    expect(cfg).not.toMatch(/skipWaiting/);
  });
});

describe('R4-6 backup round trip', () => {
  const rules = loadFixture('br-mega-sena').rules;
  const tickets = [ticketOf(rules, 6), ticketOf(rules, 7)];
  it('exports and imports paper-trade and syndicate presets into a fresh store without PII', async () => {
    const a = P4Storage.memory();
    const b = P4Storage.memory();
    try {
      await a.putPreset({ id: 'pt', kind: 'paper-trade', gameSlug: rules.slug, name: 'Paper', data: { tickets, startContestId: 3003, createdAt: 1 } });
      await a.putPreset({ id: 'sy', kind: 'syndicate', gameSlug: rules.slug, name: 'Sheet', data: { members: [{ alias: 'Seat 1', shares: 1 }, { alias: 'Seat 2', shares: 2 }], ticketCost: 78, tickets, sharesTotal: 3 } });
      const out = await a.exportVault();
      expect(scanPii(out)).toEqual([]);
      const r = await b.importVault(JSON.stringify(out), 'replace');
      expect(r.stripped).toEqual([]);
      const back = await b.listPresets(rules.slug);
      expect(back.map((p) => p.id).sort()).toEqual(['pt', 'sy']);
      for (const p of back) expect(p.data).toEqual((await a.listPresets(rules.slug)).find((x) => x.id === p.id)!.data);
      // PII input is rejected
      const evil = { ...out, presets: [{ ...out.presets[0]!, data: { ...out.presets[0]!.data, email: 'someone@example.com' } }] };
      await expect(b.importVault(JSON.stringify(evil), 'merge')).rejects.toBeInstanceOf(SchemaError);
    } finally {
      a.close();
      b.close();
    }
  });
  it('a #v1= pack decodes to the same tickets and rejects PII', () => {
    const e = encodeUrlPack({ v: 1, slug: rules.slug, tickets });
    expect(e.ok).toBe(true);
    if (e.ok) expect(decodeUrlPack(e.hash).tickets).toEqual(tickets);
    expect(encodeUrlPack({ v: 1, slug: rules.slug, tickets, email: 'x@y.zz' } as never)).toMatchObject({ ok: false, reason: 'PII' });
  });
});

describe('R4-7 ITP notice', () => {
  const rules = loadFixture('us-powerball').rules;
  const vault = (ua: string, standalone = false) => {
    vi.stubGlobal('navigator', { userAgent: ua, standalone });
    ctx.value = { rules, fmt: makeFormatter('en-US', rules.currency), locale: 'en-US', storage: null, rpc: null, workerRev: null, game: null, tickets: [], setTickets: () => undefined };
    return withI18n(<Vault />);
  };
  const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1';
  it('shows the 7-day banner with the Home Screen hint on iOS Safari', () => {
    const html = vault(IPHONE);
    expect(html).toMatch(/class="banner bannerStale" role="status">Safari clears web storage after 7 inactive days/);
    expect(html).toContain('Add this app to your Home Screen');
  });
  it('shows plain text on other browsers and in standalone mode', () => {
    for (const html of [vault('Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36'), vault(IPHONE, true)]) {
      expect(html).toContain('Safari clears web storage after 7 inactive days');
      expect(html).not.toContain('bannerStale');
    }
  });
});

describe('R4-8 Safari-safe download', () => {
  it('attaches the anchor, clicks, removes it and revokes the URL after a delay', () => {
    vi.useFakeTimers();
    const log: string[] = [];
    const anchor = { href: '', download: '', style: {} as Record<string, string>, click: () => log.push('click'), remove: () => log.push('remove') };
    vi.stubGlobal('document', { createElement: () => anchor, body: { appendChild: () => log.push('append') } });
    const revoke = vi.fn(() => log.push('revoke'));
    vi.stubGlobal('URL', Object.assign(class {}, { createObjectURL: () => 'blob:x', revokeObjectURL: revoke }));
    saveBlob({} as Blob, 'p4lottery-vault.json');
    expect(log).toEqual(['append', 'click', 'remove']);
    expect(anchor.href).toBe('blob:x');
    expect(anchor.download).toBe('p4lottery-vault.json');
    expect(revoke).not.toHaveBeenCalled();
    vi.advanceTimersByTime(REVOKE_DELAY_MS - 1);
    expect(revoke).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(revoke).toHaveBeenCalledWith('blob:x');
    expect(REVOKE_DELAY_MS).toBeGreaterThanOrEqual(30_000);
  });
});
