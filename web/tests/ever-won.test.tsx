import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it, vi } from 'vitest';
import { packDraws, type DrawRulesV1, type Ticket } from '../src/contracts';
import { buildDataset, everWon, type EverWonResult } from '../src/engine';
import { createI18n, makeFormatter, RESOURCES } from '../src/i18n';
import type { ArchetypesFixture } from './parity-core';
import { fixtureDataset, loadFixture, publicJson } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import EverWonView, { EverWonResults, isPrizeTier, orderTierKeys, scanTicket, ticketFits } from '../src/ui/views/EverWon';

const here = dirname(fileURLToPath(import.meta.url));
const archetypes = JSON.parse(readFileSync(join(here, 'fixtures', 'ever-won-archetypes.v1.json'), 'utf-8')) as ArchetypesFixture;
const archetype = (slug: string) => archetypes.games.find((g) => g.slug === slug)!;

/** Every list holds exactly `combined[key]` hits, and the hits are in draw order. */
function expectListsMatchCombined(r: EverWonResult) {
  expect(Object.keys(r.hitsByTier).sort()).toEqual(Object.keys(r.combined).sort());
  for (const [key, hits] of Object.entries(r.hitsByTier)) {
    expect(hits.length, key).toBe(r.combined[key]);
    for (let i = 1; i < hits.length; i++) {
      const a = hits[i - 1]!;
      const b = hits[i]!;
      expect(a.date <= b.date, `${key} chronological`).toBe(true);
      expect(a.contestId < b.contestId || (a.contestId === b.contestId && a.outcome < b.outcome), `${key} order`).toBe(true);
    }
  }
}

describe('everWon hitsByTier (engine)', () => {
  for (const name of ['br-mega-sena', 'br-lotofacil', 'us-powerball', 'br-lotomania'] as const) {
    it(`${name}: lists every hit per tier, chronologically, equal to combined`, () => {
      const f = loadFixture(name);
      const ds = fixtureDataset(f);
      for (const pools of [f.golden.ticketPools, f.golden.seqPools] as number[][][]) {
        const r = everWon(ds, { ticket: { pools } });
        expectListsMatchCombined(r);
        expect(Object.values(r.hitsByTier).reduce((n, h) => n + h.length, 0)).toBe(r.eligibleDraws);
        for (const hits of Object.values(r.hitsByTier)) for (const h of hits) expect(h.outcome).toBe(0);
      }
    });
  }

  it('skips early eras for a Powerball ticket above the early main maximum and lists none of them', () => {
    const f = loadFixture('us-powerball');
    const ds = fixtureDataset(f);
    const r = everWon(ds, { ticket: { pools: [[1, 14, 28, 42, 69], [26]] } });
    expect(r.skippedByEra).toBeGreaterThan(0);
    expect(r.eligibleDraws + r.skippedByEra).toBe(r.drawsScanned);
    expectListsMatchCombined(r);
    const era = f.rules.matrixEras.find((e) => e.mainMax >= 69)!;
    for (const hits of Object.values(r.hitsByTier)) for (const h of hits) expect(h.date >= era.effectiveFrom).toBe(true);
  });

  it('Euro Millions star 12 skips every draw before the 2016 era', () => {
    const g = archetype('eu/euro-millions');
    const ds = buildDataset(g.rules, packDraws(g.rules, g.draws));
    const r = everWon(ds, { ticket: g.tickets[1]! });
    expect(r.skippedByEra).toBeGreaterThan(0);
    expect(r.eligibleDraws).toBe(g.draws.length - r.skippedByEra);
    expectListsMatchCombined(r);
    for (const hits of Object.values(r.hitsByTier)) for (const h of hits) expect(h.date >= '2016-09-24').toBe(true);
  });

  it('lists the zero-match tier of a Lotomania ticket with its dates', () => {
    const f = loadFixture('br-lotomania');
    const r = everWon(fixtureDataset(f), { ticket: { pools: f.golden.ticketPools } });
    expect(r.hitsByTier['0+0']!.length).toBe(r.combined['0+0']);
    expect(r.hitsByTier['0+0']!.length).toBeGreaterThan(0);
    expect(r.hitsByTier['0+0']![0]!.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it('Dupla Sena counts and lists each sub-draw with its outcome index', () => {
    const rules = publicJson<DrawRulesV1>('rules/br-dupla-sena.json');
    const draws = [
      { contestId: 1, date: '2024-01-03', draws: [{ pools: [[1, 2, 3, 4, 5, 6]] }, { pools: [[7, 8, 9, 10, 11, 12]] }] },
      { contestId: 2, date: '2024-01-06', draws: [{ pools: [[7, 8, 9, 10, 11, 12]] }, { pools: [[1, 2, 3, 4, 5, 6]] }] },
    ];
    const ds = buildDataset(rules, packDraws(rules, draws));
    const r = everWon(ds, { ticket: { pools: [[1, 2, 3, 4, 5, 6]] } });
    expect(r.hitsByTier['6+0']).toEqual([
      { contestId: 1, date: '2024-01-03', outcome: 0 },
      { contestId: 2, date: '2024-01-06', outcome: 1 },
    ]);
    expect(r.hitsByTier['0+0']).toEqual([
      { contestId: 1, date: '2024-01-03', outcome: 1 },
      { contestId: 2, date: '2024-01-06', outcome: 0 },
    ]);
    expectListsMatchCombined(r);
    // synthetic archetype golden: outcome indexes beyond 0 are present
    const g = archetype('br/dupla-sena');
    const big = everWon(buildDataset(g.rules, packDraws(g.rules, g.draws)), { ticket: g.tickets[1]! });
    expect(Object.values(big.hitsByTier).some((h) => h.some((x) => x.outcome === 1))).toBe(true);
    expectListsMatchCombined(big);
  });

  it('Dia de Sorte lists split by the month hit (main+bonus+cat keys)', () => {
    const rules = publicJson<DrawRulesV1>('rules/br-dia-de-sorte.json');
    const draws = [
      { contestId: 1, date: '2024-01-02', draws: [{ pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 3 } }] },
      { contestId: 2, date: '2024-01-09', draws: [{ pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 5 } }] },
    ];
    const ds = buildDataset(rules, packDraws(rules, draws));
    const r = everWon(ds, { ticket: { pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 3 } } });
    expect(r.hitsByTier).toEqual({
      '7+0+1': [{ contestId: 1, date: '2024-01-02', outcome: 0 }],
      '7+0+0': [{ contestId: 2, date: '2024-01-09', outcome: 0 }],
    });
  });

  it('keeps combined, eligible, skippedByEra and notable shapes', () => {
    const f = loadFixture('br-mega-sena');
    const r = everWon(fixtureDataset(f), { ticket: { pools: f.golden.ticketPools }, maxNotable: 3 });
    expect(Object.keys(r).sort()).toEqual(['byOutcome', 'combined', 'drawsScanned', 'eligibleDraws', 'expected', 'hitsByTier', 'notable', 'skippedByEra']);
    expect(r.notable).toHaveLength(3);
    expect(Object.keys(r.notable[0]!).sort()).toEqual(['bonus', 'cat', 'contestId', 'date', 'key', 'main', 'outcome']);
  });
});

describe('orderTierKeys and isPrizeTier', () => {
  it('orders best first by main, bonus, then category hits', () => {
    expect(orderTierKeys(['0+0', '6+0', '2+1', '2+0', '10+0'])).toEqual(['10+0', '6+0', '2+1', '2+0', '0+0']);
    expect(orderTierKeys(['3+0+0', '3+0+1', '7+0+0'])).toEqual(['7+0+0', '3+0+1', '3+0+0']);
  });
  it('flags only the no-match tier of a game with a zero-match prize', () => {
    expect(isPrizeTier({ supportsZeroMatchPrize: true }, '0+0')).toBe(true);
    expect(isPrizeTier({ supportsZeroMatchPrize: true }, '1+0')).toBe(false);
    expect(isPrizeTier({}, '0+0')).toBe(false);
  });
});

describe('ticketFits', () => {
  const rulesOf = (name: string) => loadFixture(name).rules;
  const mega: Ticket = { pools: [[1, 2, 3, 4, 5, 6]] };

  it('accepts a Mega-Sena ticket on Mega-Sena rules', () => {
    expect(ticketFits(rulesOf('br-mega-sena'), mega)).toBe(true);
  });
  it('rejects a Mega-Sena ticket on Powerball (missing bonus pool, wrong pick count) and Lotofacil (too few picks)', () => {
    expect(ticketFits(rulesOf('us-powerball'), mega)).toBe(false);
    expect(ticketFits(rulesOf('br-lotofacil'), mega)).toBe(false);
  });
  it('rejects out-of-range values, extra pools and a wrong pick count', () => {
    const pb = rulesOf('us-powerball');
    expect(ticketFits(pb, { pools: [[1, 2, 3, 4, 69], [26]] })).toBe(true);
    expect(ticketFits(pb, { pools: [[1, 2, 3, 4, 70], [26]] })).toBe(false);
    expect(ticketFits(pb, { pools: [[1, 2, 3, 4, 5], [27]] })).toBe(false);
    expect(ticketFits(pb, { pools: [[1, 2, 3, 4], [26]] })).toBe(false);
    expect(ticketFits(rulesOf('br-mega-sena'), { pools: [[1, 2, 3, 4, 5, 6], [1]] })).toBe(false);
    expect(ticketFits(rulesOf('br-mega-sena'), { pools: [[0, 2, 3, 4, 5, 6]] })).toBe(false);
  });
});

describe('EverWonResults (SSR)', () => {
  const render = (name: string, pools: number[][], locale: 'en-US' | 'pt-BR' = 'en-US') => {
    const f = loadFixture(name);
    const ds = fixtureDataset(f);
    const res = everWon(ds, { ticket: { pools } });
    const fmt = makeFormatter(locale, f.rules.currency);
    const html = renderToString(
      <I18nextProvider i18n={createI18n(locale)}>
        <EverWonResults res={res} rules={f.rules} fmt={fmt} />
      </I18nextProvider>,
    ).replace(/<!-- -->/g, '');
    return { html, res, fmt, rules: f.rules };
  };

  for (const name of ['br-mega-sena', 'br-lotofacil', 'us-powerball'] as const) {
    it(`${name}: shows a collapsed date list per tier with every contest and date`, () => {
      const f = loadFixture(name);
      const { html, res, fmt } = render(name, f.golden.ticketPools);
      expect(html.match(/<details>/g)?.length).toBe(Object.keys(res.combined).length);
      expect(html).not.toContain('<details open');
      for (const [key, hits] of Object.entries(res.hitsByTier)) {
        expect(html).toContain(`data-tier="${key}"`);
        expect(html).toContain(`Show ${fmt.n(hits.length)} draws`);
        const first = hits[0]!;
        expect(html).toContain(`#${first.contestId} · ${fmt.date(first.date)}`);
      }
      expect(html).not.toContain('data-testid="prize-tier"');
      expect(html).toContain('data-testid="honesty-odds"');
    });
  }

  it('Powerball tier keys keep the bonus hit (main+bonus) in the label', () => {
    const f = loadFixture('us-powerball');
    const { html, res } = render('us-powerball', f.golden.ticketPools);
    const bonusKey = Object.keys(res.combined).find((k) => k.endsWith('+1'))!;
    expect(bonusKey).toBeDefined();
    expect(html).toContain(`data-tier="${bonusKey}"`);
    expect(html).toContain('1 bonus');
  });

  it('Lotomania shows the 0+0 tier flagged as a prize tier', () => {
    const f = loadFixture('br-lotomania');
    const { html, res } = render('br-lotomania', f.golden.ticketPools);
    expect(res.combined['0+0']).toBeGreaterThan(0);
    const row = html.slice(html.indexOf('data-tier="0+0"'));
    expect(row.slice(0, row.indexOf('</tr>'))).toContain('data-testid="prize-tier"');
    expect(html.match(/data-testid="prize-tier"/g)).toHaveLength(1);
    expect(html).toContain('Prize tier');
  });

  it('localizes the toggle and the prize flag (pt-BR)', () => {
    const f = loadFixture('br-lotomania');
    const { html, fmt, res } = render('br-lotomania', f.golden.ticketPools, 'pt-BR');
    expect(html).toContain('Faixa premiada');
    expect(html).toContain(`Mostrar ${fmt.n(res.combined['0+0']!)} sorteios`);
  });

  it('Dupla Sena shows the sub-draw index next to each date', () => {
    const g = archetype('br/dupla-sena');
    const res = everWon(buildDataset(g.rules, packDraws(g.rules, g.draws)), { ticket: g.tickets[1]! });
    const fmt = makeFormatter('en-US', g.rules.currency);
    const html = renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <EverWonResults res={res} rules={g.rules} fmt={fmt} />
      </I18nextProvider>,
    ).replace(/<!-- -->/g, '');
    expect(html).toContain(' · 1/2');
    expect(html).toContain(' · 2/2');
  });
});

describe('scan failure and saved ticket', () => {
  const tk: Ticket = { pools: [[1, 2, 3, 4, 5, 6]] };

  it('a rejected RPC resolves to a failed outcome and never rejects', async () => {
    const rpc = { call: () => ({ promise: Promise.reject(new Error('boom')) }) };
    await expect(scanTicket(rpc, tk)).resolves.toEqual({ failed: true });
  });

  it('a synchronous throw is also contained', async () => {
    const rpc = {
      call: (): { promise: Promise<EverWonResult> } => {
        throw new Error('no worker');
      },
    };
    await expect(scanTicket(rpc, tk)).resolves.toEqual({ failed: true });
  });

  it('a successful RPC resolves to its result', async () => {
    const f = loadFixture('br-mega-sena');
    const res = everWon(fixtureDataset(f), { ticket: { pools: f.golden.ticketPools } });
    const calls: unknown[] = [];
    const rpc = {
      call: (type: 'EVER_WON', params: { ticket: Ticket }) => {
        calls.push([type, params]);
        return { promise: Promise.resolve(res) };
      },
    };
    await expect(scanTicket(rpc, tk)).resolves.toEqual({ res });
    expect(calls).toEqual([['EVER_WON', { ticket: tk }]]);
  });

  it('has the four new keys in every locale', () => {
    for (const locale of Object.keys(RESOURCES)) {
      const ew = (RESOURCES as Record<string, { translation: { everWon: Record<string, string> } }>)[locale]!.translation.everWon;
      for (const k of ['error', 'datesToggle', 'prizeTier', 'runSaved']) expect(ew[k], `${locale}.${k}`).toBeTruthy();
    }
  });

  it('renders a saved-ticket button that scans at once, enabled when history is loaded', () => {
    const f = loadFixture('br-mega-sena');
    const base = { rules: f.rules, fmt: makeFormatter('en-US', f.rules.currency), rpc: null, tickets: [{ pools: [[1, 2, 3, 4, 5, 6]] }] };
    const html = (game: unknown) => {
      ctx.value = { ...base, game };
      return renderToString(
        <I18nextProvider i18n={createI18n('en-US')}>
          <EverWonView />
        </I18nextProvider>,
      );
    };
    const withHistory = html({ slug: f.rules.slug });
    expect(withHistory).toContain('Scan my saved ticket');
    expect(withHistory).not.toMatch(/<button[^>]*disabled=""[^>]*>Scan my saved ticket/);
    expect(html(null)).toMatch(/<button[^>]*disabled=""[^>]*>Scan my saved ticket/);
    // a ticket from another game is not offered
    ctx.value = { ...base, game: { slug: f.rules.slug }, rules: loadFixture('us-powerball').rules };
    expect(
      renderToString(
        <I18nextProvider i18n={createI18n('en-US')}>
          <EverWonView />
        </I18nextProvider>,
      ),
    ).not.toContain('Scan my saved ticket');
  });
});
