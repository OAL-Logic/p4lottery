import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it, vi } from 'vitest';
import type { DrawRulesV1 } from '../src/contracts';
import { lnChoose, oddsTable, poolSizes, taxEstimate, tierOdds } from '../src/engine';
import { createI18n, makeFormatter } from '../src/i18n';
import { loadFixture, publicJson } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown, rows: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));
vi.mock('../src/ui/views/hooks', () => ({ useOdds: () => ctx.rows }));

import Odds from '../src/ui/views/Odds';

const GAMES = ['br-mega-sena', 'br-lotofacil', 'us-powerball', 'br-lotomania'] as const;

/** Independent log-gamma reference for one hypergeometric pool. */
function lnHyper(N: number, d: number, n: number, j: number): number {
  return lnChoose(n, j) + lnChoose(N - n, d - j) - lnChoose(N, d);
}

/** Log-gamma probability of a (main, bonus) tier; the games here have at most one bonus pool. */
function logGammaP(rules: DrawRulesV1, picks: number, main: number, bonus: number): number {
  const sizes = poolSizes(rules);
  let ln = lnHyper(sizes.main, rules.mainPool.drawCount, picks, main);
  rules.bonusPools.forEach((bp, i) => {
    ln += lnHyper(sizes.bonus[i]!, bp.drawCount, bp.minPick, bonus);
  });
  return Math.exp(ln);
}

describe('odds engine vs goldens (R1-1)', () => {
  for (const name of GAMES) {
    it(`${name}: ways/total match the Python goldens, p matches log-gamma, tiers sum to 1`, () => {
      const f = loadFixture(name);
      const odds = f.golden.odds as Record<string, { key: string; ways: string; total: string }[]>;
      for (const [picks, golden] of Object.entries(odds)) {
        const tiers = tierOdds(f.rules, Number(picks));
        expect(tiers.length, `${name} picks=${picks}`).toBe(golden.length);
        let sum = 0;
        for (const g of golden) {
          const x = tiers.find((t) => t.key === g.key)!;
          expect(x, `${name} ${picks} ${g.key}`).toBeDefined();
          expect([x.ways, x.total]).toEqual([g.ways, g.total]);
          const ref = logGammaP(f.rules, Number(picks), x.main, x.bonus);
          expect(Math.abs(x.p - ref) / ref, `${name} ${picks} ${g.key}`).toBeLessThan(1e-9);
          sum += x.p;
        }
        expect(Math.abs(sum - 1)).toBeLessThan(1e-12);
      }
    });
  }

  it('Powerball 5 picks: jackpot is 1 in 292,201,338 and covers main plus bonus', () => {
    const f = loadFixture('us-powerball');
    const jp = oddsTable(f.rules)[0]!.jackpot;
    expect(jp.ways).toBe('1');
    expect(jp.total).toBe('292201338');
    expect(jp.key).toBe('5+1');
  });
});

describe('taxEstimate (R1-5, R1-6)', () => {
  const base = { jackpot: 100_000_000, cashShare: 50, federal: 24, state: 0, years: 30, growth: 5 };

  it('happy path', () => {
    const r = taxEstimate(base);
    expect(r.cashNet).toBeCloseTo(38_000_000, 4);
    expect(r.annuityNet).toBeCloseTo(76_000_000, 4);
    let w = 0;
    for (let i = 0; i < 30; i++) w += 1.05 ** i;
    expect(r.firstPaymentNet).toBeCloseTo(76_000_000 * (1 / w), 4);
  });

  it('clamps combined rates above 100 so nothing is negative', () => {
    const r = taxEstimate({ ...base, federal: 80, state: 70 });
    expect(r).toEqual({ cashNet: 0, annuityNet: 0, firstPaymentNet: 0 });
    const r2 = taxEstimate({ ...base, federal: 250, state: 0, cashShare: 400 });
    expect(r2.cashNet).toBe(0);
    expect(r2.annuityNet).toBe(0);
  });

  it('turns NaN, infinity and negatives into 0 and keeps results finite', () => {
    for (const bad of [Number.NaN, -5, Number.POSITIVE_INFINITY]) {
      const r = taxEstimate({ jackpot: bad, cashShare: bad, federal: bad, state: bad, years: bad, growth: bad });
      for (const v of Object.values(r)) {
        expect(Number.isFinite(v)).toBe(true);
        expect(v).toBeGreaterThanOrEqual(0);
      }
    }
    const neg = taxEstimate({ ...base, federal: -10, state: -10, growth: -50 });
    expect(neg.annuityNet).toBe(100_000_000);
    expect(neg.firstPaymentNet).toBeCloseTo(100_000_000 / 30, 4);
  });

  it('rounds years to an integer of at least 1', () => {
    const one = taxEstimate({ ...base, years: 0, growth: 0 });
    expect(one.firstPaymentNet).toBeCloseTo(76_000_000, 4);
    expect(taxEstimate({ ...base, years: 0.4 }).firstPaymentNet).toBeCloseTo(76_000_000, 4);
    expect(taxEstimate({ ...base, years: 2.6, growth: 0 }).firstPaymentNet).toBeCloseTo(76_000_000 / 3, 4);
    const huge = taxEstimate({ ...base, years: 1e12, growth: 100 });
    expect(Number.isFinite(huge.firstPaymentNet)).toBe(true);
  });
});

describe('Odds view (SSR)', () => {
  const render = (name: (typeof GAMES)[number], locale: 'en-US' | 'pt-BR', rules0?: DrawRulesV1) => {
    const rules = rules0 ?? loadFixture(name).rules;
    const table = oddsTable(rules);
    const fmt = makeFormatter(locale, rules.currency);
    ctx.value = { rules, fmt, prizes: {}, setPrizes: () => undefined };
    ctx.rows = table;
    const html = renderToString(
      <I18nextProvider i18n={createI18n(locale)}>
        <Odds />
      </I18nextProvider>,
    ).replace(/<!-- -->/g, '');
    return { html, table, fmt, rules };
  };
  const section = (html: string, testid: string) => {
    const i = html.indexOf(`data-testid="${testid}"`);
    expect(i, testid).toBeGreaterThan(-1);
    const tag = html.slice(0, i).lastIndexOf('<');
    const name = html.slice(tag + 1).match(/^\w+/)![0];
    return html.slice(tag, html.indexOf(`</${name}>`, i));
  };

  it('Lotomania 50 picks and Powerball 5 picks show one row per tier, uncapped (R1-2)', () => {
    for (const name of ['br-lotomania', 'us-powerball'] as const) {
      const { html, table } = render(name, 'en-US');
      const tiers = section(html, 'tier-table');
      expect(tiers.match(/<tr>/g)?.length).toBe(table[0]!.tiers.length);
      expect(tiers.match(/<tr>/g)!.length).toBeGreaterThan(name === 'br-lotomania' ? 14 : 11);
    }
  });

  it('lists one odds row per pick size from minPick to maxPick', () => {
    const { html, rules } = render('br-mega-sena', 'en-US');
    const rows = section(html, 'odds-table').match(/<tr aria-selected/g)!;
    expect(rows.length).toBe(rules.mainPool.maxPick - rules.mainPool.minPick + 1);
  });

  it('formats cost per locale with tabular numeral cells (R1-3)', () => {
    const br = render('br-mega-sena', 'pt-BR');
    const t = section(br.html, 'odds-table');
    expect(t).toContain(br.fmt.cur(br.table[0]!.cost));
    expect(t).toMatch(/R\$/);
    expect(t).toContain('class="r"');
    const us = render('us-powerball', 'en-US');
    expect(section(us.html, 'odds-table')).toContain('$2.00');
    // tabular numerals come from the shared table cell rule
    expect(us.html).toContain('1 in 292,201,338');
  });

  it('explainer lists N, d, n for each pool and the jackpot count (R1-4)', () => {
    const mega = render('br-mega-sena', 'en-US');
    const ex = section(mega.html, 'explainer');
    expect(ex).toContain('Main numbers: N = 60, d = 6, n = 6');
    expect(ex).toContain('Jackpot: 1 of 50,063,860 combinations (1 in 50,063,860)');

    const pb = render('us-powerball', 'en-US');
    const sizes = poolSizes(pb.rules);
    const ex2 = section(pb.html, 'explainer');
    expect(ex2).toContain(`N = ${sizes.main}, d = 5, n = 5`);
    expect(ex2).toContain(`N = ${sizes.bonus[0]}, d = 1, n = 1`);
    expect(ex2).toContain('Jackpot: 1 of 292,201,338 combinations');

    const pt = render('br-lotofacil', 'pt-BR');
    expect(section(pt.html, 'explainer')).toMatch(/N = 25, d = 15, n = 15/);
  });

  it('explainer lists the categorical pool so the total is reproducible (Dia de Sorte)', () => {
    const rules = publicJson<DrawRulesV1>('rules/br-dia-de-sorte.json');
    const { html } = render('br-mega-sena', 'en-US', rules);
    expect(section(html, 'explainer')).toContain('N = 12, d = 1, n = 1');
  });

  it('tax result renders localized currency (R1-5)', () => {
    const { html, fmt } = render('br-mega-sena', 'pt-BR');
    const r = section(html, 'tax-result');
    expect(r).toContain(fmt.cur(38_000_000));
    expect(r).toContain(fmt.cur(76_000_000));
  });
});
