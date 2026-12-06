import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it, vi } from 'vitest';
import type { CoveringDesignV1, DrawRulesV1 } from '../src/contracts';
import { buildWheel, simulateGuarantee, type WheelBuildResult } from '../src/engine';
import { createI18n, makeFormatter, RESOURCES } from '../src/i18n';
import type { CoveringIndexEntry } from '../src/storage/loader';
import { isDesignUnavailable, pickDesign, wheelComparison, wheelPresets } from '../src/ui/views/wheelLab';
import { loadFixture, publicJson } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import Wheels, { WheelSummary } from '../src/ui/views/Wheels';

const index = publicJson<{ designs: CoveringIndexEntry[] }>('covering/index.json').designs;
const table = (k: number) => publicJson<{ designs: CoveringDesignV1[] }>(`covering/k${k}.json`).designs;

/** The three archetypes: sparse single pool, high-density single pool, and a primary pool with a bonus pool. */
const GAMES = [
  { fixture: 'br-mega-sena', k: 6, v: 9 },
  { fixture: 'br-lotofacil', k: 15, v: 18 },
  { fixture: 'us-powerball', k: 5, v: 8 },
] as const;

describe('wheelPresets: unsupported (v, k, t, m) presets are disabled', () => {
  for (const g of GAMES) {
    it(`${g.fixture}: k=${g.k} lists every shipped (t, m) and enables exactly those with a design at v=${g.v}`, () => {
      const presets = wheelPresets(index, g.k, g.v);
      const shipped = index.filter((e) => e.k === g.k);
      const combos = new Set(shipped.map((e) => `${e.t},${e.m}`));
      expect(presets.map((p) => `${p.t},${p.m}`).sort()).toEqual([...combos].sort());
      for (const p of presets) {
        const has = shipped.some((e) => e.v === g.v && e.t === p.t && e.m === p.m);
        expect(p.entry !== undefined, `C(${g.v},${g.k},${p.t},${p.m})`).toBe(has);
      }
      expect(presets.some((p) => p.entry)).toBe(true);
    });
  }

  it('disables every preset when the pool size has no design, and lists none for an unknown k', () => {
    expect(wheelPresets(index, 6, 40).every((p) => p.entry === undefined)).toBe(true);
    expect(wheelPresets(index, 6, 40).length).toBeGreaterThan(0);
    expect(wheelPresets(index, 99, 10)).toEqual([]);
    expect(wheelPresets([], 6, 10)).toEqual([]);
  });

  it('orders presets by ascending m, then descending t', () => {
    const p = wheelPresets(index, 6, 9);
    for (let i = 1; i < p.length; i++) expect(p[i - 1]!.m < p[i]!.m || (p[i - 1]!.m === p[i]!.m && p[i - 1]!.t >= p[i]!.t)).toBe(true);
  });
});

describe('WHEEL_DESIGN_UNAVAILABLE is recoverable', () => {
  it('pickDesign throws a coded, recoverable error for a missing tuple and returns the design otherwise', () => {
    const designs = table(6);
    expect(pickDesign(designs, 9, 4, 6).blocks.length).toBeGreaterThan(0);
    let caught: unknown;
    try {
      pickDesign(designs, 59, 4, 6);
    } catch (e) {
      caught = e;
    }
    expect(caught).toMatchObject({ code: 'WHEEL_DESIGN_UNAVAILABLE', recoverable: true });
    expect(isDesignUnavailable(caught)).toBe(true);
  });

  it('isDesignUnavailable recognises only that code (worker RpcError shape included)', () => {
    expect(isDesignUnavailable({ code: 'WHEEL_DESIGN_UNAVAILABLE', message: 'x', recoverable: true })).toBe(true);
    expect(isDesignUnavailable({ code: 'INTERNAL' })).toBe(false);
    expect(isDesignUnavailable(new Error('boom'))).toBe(false);
    expect(isDesignUnavailable(null)).toBe(false);
    expect(isDesignUnavailable('WHEEL_DESIGN_UNAVAILABLE')).toBe(false);
  });
});

describe('wheel result figures per archetype (ticket count, cost, exact savings, conditional guarantee)', () => {
  for (const g of GAMES) {
    it(`${g.fixture}: cost = tickets x ticket cost, savings = full wheel cost - cost, guarantee holds in simulated draws`, () => {
      const rules = loadFixture(g.fixture).rules as DrawRulesV1;
      const pick = wheelPresets(index, g.k, g.v).filter((p) => p.entry && p.entry.size > 1 && p.entry.size < 40)[0]!;
      const design = pickDesign(table(g.k), g.v, pick.t, pick.m);
      const pool = Array.from({ length: g.v }, (_, i) => rules.mainPool.min + i * 2);
      const w = buildWheel({ design, pool, ticketCost: rules.ticketCost });
      if ('code' in w) throw new Error(w.message);

      expect(w.tickets).toHaveLength(pick.entry!.size);
      expect(w.cost).toBeCloseTo(w.tickets.length * rules.ticketCost, 9);
      expect(w.guaranteeHolds).toBe(true);
      const cmp = wheelComparison(w);
      expect(cmp.fullTickets).toBe(w.fullWheelBlocks);
      expect(cmp.saving).toBeCloseTo(w.fullWheelCost - w.cost, 9);
      expect(cmp.saving).toBeGreaterThan(0);
      expect(w.savingsPct).toBeCloseTo((cmp.saving / cmp.fullCost) * 100, 9);

      const sim = simulateGuarantee({ tickets: w.tickets.map((t) => t.pools[0]!), pool, m: pick.m, t: pick.t, trials: 2000, seed: 7 });
      expect(sim.failures).toBe(0);
      expect(sim.example!.drawn).toHaveLength(pick.m);
    });
  }

  it('wheelComparison never reports a negative saving', () => {
    const w = { cost: 10, fullWheelCost: 4, fullWheelBlocks: '4', blocks: 4, tickets: new Array(4) } as unknown as WheelBuildResult;
    expect(wheelComparison(w).saving).toBe(0);
  });

  it('wheelComparison scales the full wheel by a cartesian secondary attachment (like with like)', () => {
    const rules = loadFixture('us-powerball').rules as DrawRulesV1;
    const pick = wheelPresets(index, 5, 8).find((p) => p.entry && p.entry.size > 1)!;
    const design = pickDesign(table(5), 8, pick.t, pick.m);
    const pool = [2, 9, 14, 20, 33, 41, 55, 68];
    const options = [{ bonus: [[1]] }, { bonus: [[2]] }, { bonus: [[3]] }];
    const plain = buildWheel({ design, pool, ticketCost: rules.ticketCost }) as WheelBuildResult;
    const cart = buildWheel({ design, pool, ticketCost: rules.ticketCost, attach: { strategy: 'cartesian', options } }) as WheelBuildResult;
    const rr = buildWheel({ design, pool, ticketCost: rules.ticketCost, attach: { strategy: 'round-robin', options } }) as WheelBuildResult;
    expect(cart.tickets).toHaveLength(plain.tickets.length * 3);
    const c = wheelComparison(cart);
    expect(c.fullCost).toBeCloseTo(plain.fullWheelCost * 3, 9);
    expect(c.fullTickets).toBe((BigInt(plain.fullWheelBlocks) * 3n).toString());
    expect(c.saving).toBeCloseTo(wheelComparison(plain).saving * 3, 9);
    expect(wheelComparison(rr)).toEqual(wheelComparison(plain));
  });

  it('localizes the savings and cost in the game currency', () => {
    expect(makeFormatter('pt-BR', 'BRL').cur(1234.5)).toContain('R$');
    expect(makeFormatter('en-US', 'USD').cur(1234.5)).toBe('$1,234.50');
    const t = createI18n('en-US').t;
    expect(t('wheels.savingsAmount', { amount: '$40.00', full: '$46.00' })).toBe('You save $40.00 against the full wheel ($46.00).');
  });
});

describe('WheelSummary (step 3, SSR)', () => {
  const summary = (fixture: string, locale: 'en-US' | 'pt-BR', over: Partial<WheelBuildResult> = {}, keys: number[] = []) => {
    const g = GAMES.find((x) => x.fixture === fixture)!;
    const rules = loadFixture(fixture).rules as DrawRulesV1;
    const pick = wheelPresets(index, g.k, g.v).filter((p) => p.entry && p.entry.size > 3)[0]!;
    const design = pickDesign(table(g.k), g.v, pick.t, pick.m);
    const pool = Array.from({ length: g.v }, (_, i) => rules.mainPool.min + i);
    const built = buildWheel({ design, pool, ticketCost: rules.ticketCost });
    if ('code' in built) throw new Error(built.message);
    const wheel = { ...built, ...over };
    const fmt = makeFormatter(locale, rules.currency);
    const html = renderToString(
      <I18nextProvider i18n={createI18n(locale)}>
        <WheelSummary wheel={wheel} keys={keys} rules={rules} fmt={fmt} />
      </I18nextProvider>,
    );
    return { html: html.replace(/<!-- -->/g, ''), wheel, fmt, pick, rules };
  };

  for (const g of GAMES) {
    it(`${g.fixture}: shows ticket count, localized cost, exact saving, guarantee copy and an inline honesty badge`, () => {
      const { html, wheel, fmt, pick } = summary(g.fixture, 'en-US');
      const cmp = wheelComparison(wheel);
      expect(html).toContain('data-testid="honesty-wheel"');
      expect(html).not.toMatch(/aria-label="(close|dismiss)/i);
      expect(html).toContain(`>${fmt.n(wheel.tickets.length)}<`);
      expect(html).toContain(fmt.cur(wheel.cost));
      expect(html).toContain(`You save ${fmt.cur(cmp.saving)} against the full wheel (${fmt.cur(cmp.fullCost)}).`);
      expect(html).toContain(
        `Conditional guarantee: if ${pick.m} drawn numbers fall among your ${g.v} chosen numbers, at least one ticket matches ${pick.t} or more.`,
      );
    });
  }

  it('renders money in the pt-BR currency format', () => {
    const { html, wheel, fmt } = summary('br-mega-sena', 'pt-BR');
    expect(fmt.cur(wheel.cost)).toContain('R$');
    expect(html).toContain(`Você economiza ${fmt.cur(wheelComparison(wheel).saving)}`);
  });

  it('shows the key-number guarantee copy when key numbers are used', () => {
    const { html } = summary('br-mega-sena', 'en-US', {}, [7]);
    expect(html).toContain('Key numbers 7: if all key numbers are drawn');
  });

  it('shows the exact saving but not the guarantee for a budget-reduced wheel', () => {
    const { html, wheel, fmt } = summary('br-mega-sena', 'en-US', { guaranteeHolds: false, coverageFraction: 0.5 });
    expect(html).toContain('Budget-reduced wheel: 50% of cases are covered. The guarantee no longer holds.');
    expect(html).toContain(`You save ${fmt.cur(wheelComparison(wheel).saving)}`);
    expect(html).not.toContain('Conditional guarantee:');
    expect(html).toContain('data-testid="honesty-wheel"');
  });
});

describe('Wheel lab view (SSR)', () => {
  const render = (fixture: string, locale: 'en-US' | 'pt-BR' = 'en-US') => {
    const rules = loadFixture(fixture).rules as DrawRulesV1;
    ctx.value = {
      status: 'ready',
      rules,
      fmt: makeFormatter(locale, rules.currency),
      tickets: [],
      setTickets: () => undefined,
      setView: () => undefined,
      rpc: null,
    };
    return renderToString(
      <I18nextProvider i18n={createI18n(locale)}>
        <Wheels />
      </I18nextProvider>,
    );
  };

  for (const g of GAMES) {
    it(`${g.fixture}: shows the Pick, Generate and Check steps with non-dismissible inline honesty notices`, () => {
      const html = render(g.fixture);
      expect(html).toContain('1. Pick');
      expect(html).toContain('2. Generate');
      expect((html.match(/data-testid="honesty-wheel"/g) ?? []).length).toBeGreaterThanOrEqual(2);
      expect(html).toContain('No prediction. No guarantee of prize.');
      expect(html).not.toMatch(/aria-label="(close|dismiss)/i);
      // Generate stays disabled until a supported preset is chosen and the worker is ready.
      expect(html).toMatch(/<button[^>]*disabled=""[^>]*>Generate<\/button>/);
    });
  }

  it('every locale ships the new wheel-lab strings with the same placeholders', () => {
    const en = (RESOURCES['en-US'].translation as any).wheels as Record<string, string>;
    for (const loc of ['de', 'fr', 'es', 'pt-BR'] as const) {
      const w = (RESOURCES[loc].translation as any).wheels as Record<string, string>;
      for (const key of ['savingsAmount', 'buildFailed', 'simulateFailed']) {
        expect(w[key], `${loc}.wheels.${key}`).toBeTruthy();
        expect([...(w[key]!.match(/{{\w+}}/g) ?? [])].sort()).toEqual([...(en[key]!.match(/{{\w+}}/g) ?? [])].sort());
      }
    }
  });
});
