import 'fake-indexeddb/auto';
import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { DrawRulesV1, Ticket, VaultPreset, VaultPresetKind } from '../src/contracts';
import { everWon, oddsTable } from '../src/engine';
import { createI18n, makeFormatter } from '../src/i18n';
import { P4Storage, checkAliases, currencyFractionDigits, normalizeShares, splitSheet, ticketBets, ticketPrice } from '../src/storage';
import { ARCHETYPES, fixtureDataset, fixtureRecords, loadFixture } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import Vault, { PaperLedger, SyndicateSheet, bestTier } from '../src/ui/views/Vault';

const nums = (from: number, n: number) => Array.from({ length: n }, (_, i) => from + i);

/** A ticket with `picks` main numbers and the minimum picks of each bonus pool. */
function ticketOf(rules: DrawRulesV1, picks: number): Ticket {
  return {
    pools: [nums(rules.mainPool.min, picks), ...rules.bonusPools.map((b) => nums(b.min, b.minPick))],
  };
}

const sumOf = (xs: number[]) => xs.reduce((a, b) => a + b, 0);

describe('ticketPrice and splitSheet (R2-1, R2-2, R2-3, R2-4)', () => {
  it('prices a ticket as C(picks, minPick) x ticketCost, equal to the odds table row (four archetypes)', () => {
    for (const name of ARCHETYPES) {
      const { rules } = loadFixture(name);
      for (const row of oddsTable(rules)) {
        const tk = ticketOf(rules, row.picks);
        expect(ticketBets(rules, tk), `${name} ${row.picks}`).toBe(Number(row.bets));
        expect(ticketPrice(rules, tk), `${name} ${row.picks}`).toBe(row.cost);
      }
    }
    const mega = loadFixture('br-mega-sena').rules;
    expect(ticketBets(mega, ticketOf(mega, 7))).toBe(7);
    expect(ticketPrice(mega, ticketOf(mega, 7))).toBe(7 * mega.ticketCost);
    const loto = loadFixture('br-lotomania').rules;
    expect(ticketBets(loto, ticketOf(loto, 50))).toBe(1);
    const pb = loadFixture('us-powerball').rules;
    expect(ticketBets(pb, ticketOf(pb, 5))).toBe(1);
  });

  it('splits cost and prize exactly by largest remainder in minor units', () => {
    const r = splitSheet({
      unitCost: 5,
      tickets: [1, 1],
      prize: 100.01,
      members: [
        { alias: 'Seat 1', shares: 1 },
        { alias: 'Seat 2', shares: 1 },
        { alias: 'Seat 3', shares: 1 },
      ],
    });
    expect(r.totalCostMinor).toBe(1000);
    expect(r.seats.map((s) => s.costMinor)).toEqual([334, 333, 333]);
    expect(r.prizeTotalMinor).toBe(10001);
    expect(r.seats.map((s) => s.prizeMinor)).toEqual([3334, 3334, 3333]);
    expect(sumOf(r.seats.map((s) => s.costMinor))).toBe(r.totalCostMinor);
    expect(sumOf(r.seats.map((s) => s.prizeMinor))).toBe(r.prizeTotalMinor);
    expect(r.totalCost).toBe(10);
  });

  it('weights seats by shares and always adds up (four archetypes, 7-pick Mega-Sena)', () => {
    for (const name of ARCHETYPES) {
      const { rules } = loadFixture(name);
      const bets = [ticketBets(rules, ticketOf(rules, rules.mainPool.minPick)), ticketBets(rules, ticketOf(rules, Math.min(rules.mainPool.maxPick, rules.mainPool.minPick + 1)))];
      for (const members of [[3, 1, 1], [1, 2, 7], [5, 5]]) {
        const r = splitSheet({ unitCost: rules.ticketCost, tickets: bets, prize: 12345.67, members: members.map((shares, i) => ({ alias: `S${i}`, shares })) });
        expect(sumOf(r.seats.map((s) => s.costMinor)), name).toBe(r.totalCostMinor);
        expect(sumOf(r.seats.map((s) => s.prizeMinor)), name).toBe(r.prizeTotalMinor);
        expect(r.totalCostMinor).toBe(Math.round(rules.ticketCost * 100) * sumOf(bets));
        // the largest seat never pays less than a smaller one
        const byShares = [...r.seats].sort((a, b) => a.shares - b.shares);
        for (let i = 1; i < byShares.length; i++) expect(byShares[i]!.costMinor).toBeGreaterThanOrEqual(byShares[i - 1]!.costMinor);
      }
    }
    const mega = loadFixture('br-mega-sena').rules;
    const r = splitSheet({ unitCost: mega.ticketCost, tickets: [ticketBets(mega, ticketOf(mega, 7))], prize: 0, members: [{ alias: 'A', shares: 1 }] });
    expect(r.totalCost).toBe(42);
  });

  it('handles zero tickets: zero totals and zero seat amounts', () => {
    const r = splitSheet({ unitCost: 6, tickets: [], prize: 0, members: [{ alias: 'A', shares: 1 }, { alias: 'B', shares: 2 }] });
    expect(r.totalCostMinor).toBe(0);
    expect(r.seats.every((s) => s.costMinor === 0 && s.prizeMinor === 0)).toBe(true);
  });

  it('normalizes shares to integers of at least 1', () => {
    for (const bad of [0, -3, Number.NaN, Number.POSITIVE_INFINITY, undefined, 'x']) expect(normalizeShares(bad)).toBe(1);
    expect(normalizeShares(1.5)).toBe(2);
    expect(normalizeShares(2.4)).toBe(2);
    const r = splitSheet({ unitCost: 1, tickets: [3], prize: 0, members: [{ alias: 'A', shares: 1.5 }, { alias: 'B', shares: -1 }, { alias: 'C', shares: Number.NaN }] });
    expect(r.seats.map((s) => s.shares)).toEqual([2, 1, 1]);
    expect(sumOf(r.seats.map((s) => s.costMinor))).toBe(300);
  });

  it('honours the currency fraction digits and ignores bad money input', () => {
    expect(currencyFractionDigits('en-US', 'USD')).toBe(2);
    expect(currencyFractionDigits('ja-JP', 'JPY')).toBe(0);
    expect(currencyFractionDigits('en-US', 'not-a-currency')).toBe(2);
    const yen = splitSheet({ unitCost: 200, tickets: [1], prize: 1000, members: [{ alias: 'A', shares: 1 }, { alias: 'B', shares: 1 }, { alias: 'C', shares: 1 }], fractionDigits: 0 });
    expect(yen.seats.map((s) => s.prizeMinor)).toEqual([334, 333, 333]);
    expect(yen.seats.map((s) => s.cost)).toEqual([67, 67, 66]);
    const bad = splitSheet({ unitCost: Number.NaN, tickets: [1], prize: -5, members: [{ alias: 'A', shares: 1 }] });
    expect(bad.totalCostMinor).toBe(0);
    expect(bad.prizeTotalMinor).toBe(0);
  });

  it('checks aliases: unsafe, empty, too long and duplicate (case-insensitive)', () => {
    const m = (...a: string[]) => a.map((alias) => ({ alias, shares: 1 }));
    expect(checkAliases(m('Seat 1', 'Seat 2'))).toBe('ok');
    for (const bad of ['jane@example.com', '123456789', '', '   ', 'x'.repeat(17)]) expect(checkAliases(m('Seat 1', bad)), bad).toBe('invalid');
    expect(checkAliases(m('Seat 1', 'seat 1'))).toBe('duplicate');
    expect(checkAliases(m('Ann', ' ann '))).toBe('duplicate');
  });
});

describe('forward-only paper trade scoring (R2-6)', () => {
  for (const name of ARCHETYPES) {
    it(`${name}: counts only draws with contestId > startContestId`, () => {
      const f = loadFixture(name);
      const records = fixtureRecords(f);
      const ds = fixtureDataset(f);
      const ticket: Ticket = { pools: f.golden.ticketPools };
      const full = everWon(ds, { ticket });
      const start = records[Math.floor(records.length / 2)]!.contestId;
      const later = records.filter((r) => r.contestId > start).length;
      const r = everWon(ds, { ticket, afterContestId: start });
      expect(later).toBeGreaterThan(0);
      expect(later).toBeLessThan(records.length);
      expect(r.drawsScanned).toBe(later);
      expect(full.drawsScanned).toBe(records.length);
      expect(r.eligibleDraws + r.skippedByEra).toBe(later);
      expect(sumOf(Object.values(r.combined))).toBe(r.eligibleDraws * f.rules.drawsPerEvent);
      for (const hits of Object.values(r.hitsByTier)) for (const h of hits) expect(h.contestId).toBeGreaterThan(start);
      const last = records[records.length - 1]!.contestId;
      const none = everWon(ds, { ticket, afterContestId: last });
      expect(none.drawsScanned).toBe(0);
      expect(none.combined).toEqual({});
    });
  }
});

describe('bestTier (R2-8)', () => {
  it('picks the highest main, then bonus, among tiers with a count', () => {
    expect(bestTier({ '5+0': 2, '5+1': 1, '0+0': 40 })).toBe('5+1');
    expect(bestTier({ '3+1': 1, '4+0': 1 })).toBe('4+0');
    expect(bestTier({ '5+1': 0, '4+0': 3 })).toBe('4+0');
  });
  it('ignores zero-match tiers and returns nothing when nothing matches', () => {
    expect(bestTier({ '0+0': 12 })).toBeUndefined();
    expect(bestTier({})).toBeUndefined();
    expect(bestTier({ '2+0': 0 })).toBeUndefined();
    expect(bestTier({ '0+0+0': 3, '0+0+1': 1 })).toBe('0+0+1');
  });
});

describe('storage: presets, persist and fallback (R2-9)', () => {
  const open: P4Storage[] = [];
  afterEach(() => {
    for (const s of open.splice(0)) s.close();
    vi.unstubAllGlobals();
  });
  const track = <T extends P4Storage>(s: T): T => (open.push(s), s);

  const tickets = [{ pools: [[1, 2, 3, 4, 5, 6]] }];
  const DATA: Record<VaultPresetKind, Record<string, unknown>> = {
    ticket: { tickets, note: 'keep' },
    filter: { filters: { odd: 3 }, pickCount: 6, fixed: [1], excluded: [2], bonusFixed: [], bonusExcluded: [], bonusPicks: 1 },
    wheel: { v: 10, k: 6, t: 3, m: 3, pool: nums(1, 10), keyNumbers: [1], tickets: [[1, 2, 3, 4, 5, 6]], budget: 100 },
    'paper-trade': { tickets, startContestId: 3003, createdAt: 1, note: 'n' },
    syndicate: { members: [{ alias: 'Seat 1', shares: 1 }], ticketCost: 12, tickets, sharesTotal: 1, note: 'n' },
  };

  async function roundTrip(s: P4Storage) {
    for (const [kind, data] of Object.entries(DATA) as [VaultPresetKind, Record<string, unknown>][]) {
      const saved = await s.putPreset({ id: `id-${kind}`, kind, gameSlug: 'br/mega-sena', name: `Preset ${kind}`, data });
      expect(saved.data, kind).toEqual(data);
    }
    const list = await s.listPresets('br/mega-sena');
    expect(list.map((p) => p.kind).sort()).toEqual(Object.keys(DATA).sort());
    for (const p of list) expect(p.data, p.kind).toEqual(DATA[p.kind]);
    expect(await s.listPresets('us/powerball')).toEqual([]);
  }

  it('round-trips all five preset kinds on dexie', async () => {
    const s = track(await P4Storage.open(`t-${Math.random()}`));
    expect(s.backend.kind).toBe('dexie');
    await roundTrip(s);
  });

  it('round-trips all five preset kinds on the memory fallback when IndexedDB is missing', async () => {
    vi.stubGlobal('indexedDB', undefined);
    const s = track(await P4Storage.open(`t-${Math.random()}`));
    expect(s.backend.kind).toBe('memory');
    await roundTrip(s);
  });

  it('persisted follows navigator.storage.persist: true, throws, missing', async () => {
    vi.stubGlobal('navigator', { storage: { persist: async () => true } });
    expect(track(await P4Storage.open(`t-${Math.random()}`)).persisted).toBe(true);
    vi.stubGlobal('navigator', { storage: { persist: () => { throw new Error('denied'); } } });
    expect(track(await P4Storage.open(`t-${Math.random()}`)).persisted).toBe(false);
    vi.stubGlobal('navigator', { storage: { persist: () => Promise.reject(new Error('denied')) } });
    expect(track(await P4Storage.open(`t-${Math.random()}`)).persisted).toBe(false);
    vi.stubGlobal('navigator', {});
    expect(track(await P4Storage.open(`t-${Math.random()}`)).persisted).toBe(false);
    vi.stubGlobal('navigator', { storage: {} });
    expect(track(await P4Storage.open(`t-${Math.random()}`)).persisted).toBe(false);
  });

  it('does not throw when IndexedDB and persist are both unavailable', async () => {
    vi.stubGlobal('indexedDB', undefined);
    vi.stubGlobal('navigator', {});
    const s = track(await P4Storage.open());
    expect(s.backend.kind).toBe('memory');
    expect(s.persisted).toBe(false);
  });
});

describe('storage: cross-tab sync (R2-10)', () => {
  const open: P4Storage[] = [];
  afterEach(() => {
    for (const s of open.splice(0)) s.close();
    vi.unstubAllGlobals();
  });
  const track = (s: P4Storage) => (open.push(s), s);
  const tick = () => new Promise((r) => setTimeout(r, 30));
  const base = { gameSlug: 'br/mega-sena', kind: 'ticket' as const, data: { tickets: [{ pools: [[1, 2, 3, 4, 5, 6]] }] } };

  it('peer gets presets and settings messages, also after delete and a replace import', async () => {
    const a = track(P4Storage.memory());
    const b = track(P4Storage.memory());
    const seen: string[] = [];
    b.onSync((m) => seen.push(m.type));
    await a.putPreset({ ...base, id: 'p1', name: 'One' });
    await tick();
    expect(seen).toEqual(['presets']);
    seen.length = 0;
    await a.setSettings({ locale: 'pt-BR' });
    await tick();
    expect(seen).toEqual(['settings']);
    seen.length = 0;
    await a.deletePreset('p1');
    await tick();
    expect(seen).toEqual(['presets']);
    seen.length = 0;
    await a.putPreset({ ...base, id: 'p2', name: 'Two' });
    await tick();
    seen.length = 0;
    // a replace import that adds nothing still wipes presets, so peers must hear about it
    const empty = JSON.stringify({ schema: 'p4lottery.vault', version: 1, exportedAt: 1, presets: [], settings: {} });
    await a.importVault(empty, 'replace');
    await tick();
    expect(await a.listPresets()).toEqual([]);
    expect(seen).toContain('presets');
  });

  it('unsubscribe stops delivery', async () => {
    const a = track(P4Storage.memory());
    const b = track(P4Storage.memory());
    const cb = vi.fn();
    const off = b.onSync(cb);
    off();
    await a.putPreset({ ...base, id: 'p1', name: 'One' });
    await tick();
    expect(cb).not.toHaveBeenCalled();
  });

  it('is a silent no-op when BroadcastChannel is missing', async () => {
    vi.stubGlobal('BroadcastChannel', undefined);
    const a = track(P4Storage.memory());
    const cb = vi.fn();
    a.onSync(cb);
    await expect(a.putPreset({ ...base, id: 'p1', name: 'One' })).resolves.toBeDefined();
    await expect(a.setSettings({ theme: 'system' })).resolves.toBeDefined();
    await expect(a.deletePreset('p1')).resolves.toBeUndefined();
    await tick();
    expect(cb).not.toHaveBeenCalled();
  });

  it('is a silent no-op when postMessage throws', async () => {
    class Broken {
      onmessage: unknown = null;
      postMessage() {
        throw new Error('closed');
      }
      close() {}
    }
    vi.stubGlobal('BroadcastChannel', Broken);
    const a = track(P4Storage.memory());
    await expect(a.putPreset({ ...base, id: 'p1', name: 'One' })).resolves.toBeDefined();
    await expect(a.setSettings({ eraScope: 'all' })).resolves.toMatchObject({ eraScope: 'all' });
    await expect(a.deletePreset('p1')).resolves.toBeUndefined();
  });

  it('is a silent no-op when the channel cannot be constructed', async () => {
    vi.stubGlobal('BroadcastChannel', class {
      constructor() {
        throw new Error('blocked');
      }
    });
    const a = track(P4Storage.memory());
    await expect(a.putPreset({ ...base, id: 'p1', name: 'One' })).resolves.toBeDefined();
  });
});

describe('Vault view (SSR)', () => {
  const render = (name: (typeof ARCHETYPES)[number], locale: 'en-US' | 'pt-BR', node: 'vault' | 'sheet' | 'ledger', extra: Record<string, unknown> = {}) => {
    const f = loadFixture(name);
    const rules = f.rules;
    const fmt = makeFormatter(locale, rules.currency);
    const tickets = (extra.tickets as Ticket[] | undefined) ?? [ticketOf(rules, rules.mainPool.minPick)];
    ctx.value = {
      rules,
      fmt,
      storage: null,
      rpc: null,
      workerRev: null,
      game: extra.game === undefined ? { lastContestId: 3003 } : extra.game,
      tickets,
      setTickets: () => undefined,
    };
    const el =
      node === 'vault' ? (
        <Vault />
      ) : node === 'sheet' ? (
        <SyndicateSheet initialMembers={extra.members as never} initialPrize={extra.prize as number} />
      ) : (
        <PaperLedger presets={extra.presets as VaultPreset[]} evals={(extra.evals as Record<string, string>) ?? {}} onEvaluate={() => undefined} onLoad={() => undefined} onDelete={() => undefined} />
      );
    const html = renderToString(<I18nextProvider i18n={createI18n(locale)}>{el}</I18nextProvider>).replace(/<!-- -->/g, '');
    return { html, fmt, rules, tickets };
  };
  const all = (html: string, testid: string) => [...html.matchAll(new RegExp(`data-testid="${testid}"[^>]*>([^<]*)<`, 'g'))].map((m) => m[1]!);
  /** Digits of a rendered amount: minor units for two-digit currencies. */
  const minor = (s: string) => Number(s.replace(/\D/g, ''));
  const seats = [
    { alias: 'Seat 1', shares: 1 },
    { alias: 'Seat 2', shares: 1 },
    { alias: 'Seat 3', shares: 1 },
  ];

  it('seat costs and prizes add up to the totals, in en-US and pt-BR', () => {
    for (const [name, locale] of [['br-lotofacil', 'pt-BR'], ['us-powerball', 'en-US'], ['br-mega-sena', 'pt-BR'], ['br-lotomania', 'en-US']] as const) {
      const { html, rules } = render(name, locale, 'sheet', { members: seats, prize: 100.01, tickets: [ticketOf(rules0(name), rules0(name).mainPool.minPick)] });
      const costs = all(html, 'seat-cost').map(minor);
      const prizes = all(html, 'seat-prize').map(minor);
      expect(costs.length, name).toBe(3);
      expect(sumOf(costs), name).toBe(minor(all(html, 'sheet-total-cost')[0]!));
      expect(sumOf(prizes), name).toBe(minor(all(html, 'sheet-total-prize')[0]!));
      expect(minor(all(html, 'sheet-total-prize')[0]!)).toBe(10001);
      expect(rules.currency).toBeTruthy();
    }
    const lf = render('br-lotofacil', 'pt-BR', 'sheet', { members: seats, tickets: [ticketOf(loadFixture('br-lotofacil').rules, 15)] });
    expect(all(lf.html, 'seat-cost').map(minor)).toEqual([117, 117, 116]);
  });

  it('prices a 7-number Mega-Sena ticket as seven bets', () => {
    const rules = loadFixture('br-mega-sena').rules;
    const { html, fmt } = render('br-mega-sena', 'en-US', 'sheet', { members: seats, tickets: [ticketOf(rules, 7)] });
    expect(all(html, 'sheet-total-cost')[0]).toBe(fmt.cur(7 * rules.ticketCost));
  });

  it('shows a zero state and zero amounts with no tickets, and no alert for safe aliases', () => {
    const { html, fmt } = render('br-mega-sena', 'en-US', 'sheet', { members: seats, tickets: [] });
    expect(html).toContain('data-testid="sheet-no-tickets"');
    expect(all(html, 'sheet-total-cost')[0]).toBe(fmt.cur(0));
    for (const c of all(html, 'seat-cost')) expect(c).toBe(fmt.cur(0));
    expect(html).not.toContain('role="alert"');
    expect(all(html, 'sheet-tickets')[0]).toBe('0');
  });

  it('shows the alias alert for an email, a 9-digit id, an empty alias and a duplicate', () => {
    for (const bad of ['jane@example.com', '123456789', '', 'seat 1']) {
      const members = [{ alias: 'Seat 1', shares: 1 }, { alias: bad, shares: 1 }];
      for (const locale of ['en-US', 'pt-BR'] as const) {
        const { html } = render('br-mega-sena', locale, 'sheet', { members });
        expect(html, `${locale} ${bad}`).toContain('data-testid="alias-alert"');
        expect(html).toContain('role="alert"');
      }
    }
    const en = render('br-mega-sena', 'en-US', 'sheet', { members: [{ alias: 'a@b.co', shares: 1 }] }).html;
    expect(en).toContain(createI18n('en-US').t('vault.aliasInvalid'));
  });

  it('disables saving paper-trade tickets when no game is loaded', () => {
    const none = render('br-mega-sena', 'en-US', 'vault', { game: null }).html;
    expect(none).toContain('data-testid="paper-no-game"');
    const saveLabel = createI18n('en-US').t('vault.saveTickets');
    expect(none).toMatch(new RegExp(`<button[^>]*disabled=""[^>]*>${saveLabel}</button>`));
    const loaded = render('br-mega-sena', 'en-US', 'vault').html;
    expect(loaded).not.toContain('data-testid="paper-no-game"');
    expect(loaded).not.toMatch(new RegExp(`<button[^>]*disabled=""[^>]*>${saveLabel}</button>`));
  });

  it('renders ledger rows with their evaluation text', () => {
    const presets: VaultPreset[] = [
      { id: 'a', kind: 'paper-trade', gameSlug: 'br/mega-sena', name: 'Mega-Sena · 1', updatedAt: 2, data: { tickets: [{ pools: [[1, 2, 3, 4, 5, 6]] }], startContestId: 3003 } },
      { id: 'b', kind: 'syndicate', gameSlug: 'br/mega-sena', name: 'Mega-Sena · Split sheet', updatedAt: 1, data: { members: [] } },
    ];
    const { html } = render('br-mega-sena', 'en-US', 'ledger', { presets, evals: { a: '3 new draws checked. #1: 4+0' } });
    expect(html.match(/data-testid="ledger-row"/g)!.length).toBe(2);
    expect(all(html, 'ledger-eval')).toEqual(['3 new draws checked. #1: 4+0']);
    // only the paper-trade row offers Evaluate
    expect(html.match(new RegExp(`>${createI18n('en-US').t('vault.evaluate')}<`, 'g'))!.length).toBe(1);
    expect(render('br-mega-sena', 'en-US', 'ledger', { presets: [] }).html).toContain(createI18n('en-US').t('vault.noTickets'));
  });
});

function rules0(name: (typeof ARCHETYPES)[number]): DrawRulesV1 {
  return loadFixture(name).rules;
}
