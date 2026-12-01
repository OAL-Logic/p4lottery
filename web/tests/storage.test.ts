import 'fake-indexeddb/auto';
import { describe, expect, it } from 'vitest';
import {
  P4Storage,
  SchemaError,
  decodeUrlPack,
  encodeUrlPack,
  memoryBackend,
  parseCsv,
  parseDrawFile,
  parseJson,
  URL_PACK_MAX_BYTES,
} from '../src/storage';
import { computeRevision, fromUrlSlug, packDraws, toUrlSlug, unpackDraws } from '../src/contracts';
import { fixtureRecords, loadFixture } from './helpers';

const f = loadFixture('br-mega-sena');
const records = fixtureRecords(f);

describe('contracts', () => {
  it('slug helpers use the registered adapter list', () => {
    expect(toUrlSlug('us/powerball')).toBe('us-powerball');
    expect(fromUrlSlug('us-powerball')).toBe('us/powerball');
    expect(fromUrlSlug('us-nope')).toBeNull();
    expect(fromUrlSlug('br-mega/sena')).toBeNull();
  });
  it('compact draws round-trip', () => {
    const c = packDraws(f.rules, records);
    expect(unpackDraws(f.rules, c)).toEqual(records);
    expect(computeRevision(c)).toMatch(/^r3003-500-/);
  });
});

describe('storage facade', () => {
  for (const kind of ['dexie', 'memory'] as const) {
    it(`${kind} backend: stale contest guard, CSV override, analyses invalidation`, async () => {
      const s = kind === 'dexie' ? await P4Storage.open(`t-${Math.random()}`) : P4Storage.memory();
      expect(s.backend.kind).toBe(kind);
      const first = await s.acceptSnapshot(f.rules, records, 'official');
      expect(first.accepted).toBe(true);
      await s.putAnalysis(f.rules.slug, (first as any).game.datasetRevision, { x: 1 });
      // stale payload: rejected, stored data kept
      const stale = await s.acceptSnapshot(f.rules, records.slice(0, 100), 'official');
      expect(stale).toMatchObject({ accepted: false, reason: 'STALE_CONTEST', storedLast: 3003, incomingLast: records[99]!.contestId });
      expect((await s.getGame(f.rules.slug))!.lastContestId).toBe(3003);
      // explicit import may override
      const over = await s.acceptSnapshot(f.rules, records.slice(0, 100), 'import', { override: true });
      expect(over.accepted).toBe(true);
      // revision bump invalidated the old analysis
      expect(await s.getAnalysis(f.rules.slug, (first as any).game.datasetRevision)).toBeUndefined();
      s.close();
    });
  }

  it('theme mirror writes localStorage p4_theme and tolerates missing storage', async () => {
    const store = new Map<string, string>();
    (globalThis as any).localStorage = { setItem: (k: string, v: string) => store.set(k, v), getItem: (k: string) => store.get(k) ?? null };
    const s = new P4Storage(memoryBackend());
    await s.setSettings({ theme: 'dark' });
    expect(store.get('p4_theme')).toBe('dark');
    (globalThis as any).localStorage = { setItem: () => { throw new Error('blocked'); } };
    await expect(s.setSettings({ theme: 'light' })).resolves.toBeDefined();
    delete (globalThis as any).localStorage;
    await expect(s.setSettings({ theme: 'dark' })).resolves.toBeDefined();
  });

  it('vault merge is LWW by updatedAt and replace wipes presets', async () => {
    const a = P4Storage.memory();
    await a.putPreset({ id: 'u1', kind: 'ticket', gameSlug: 'br/mega-sena', name: 'Weekly', data: { tickets: [{ pools: [[1, 2, 3, 4, 5, 6]] }] }, updatedAt: 100 });
    await a.setSettings({ theme: 'dark', locale: 'pt-BR' });
    const file = JSON.stringify(await a.exportVault());
    const b = P4Storage.memory();
    await b.putPreset({ id: 'u1', kind: 'ticket', gameSlug: 'br/mega-sena', name: 'Newer', data: {}, updatedAt: 200 });
    await b.putPreset({ id: 'u2', kind: 'ticket', gameSlug: 'br/mega-sena', name: 'Keep', data: {}, updatedAt: 50 });
    const r = await b.importVault(file, 'merge');
    expect(r).toMatchObject({ added: 0, updated: 0, skipped: 1 });
    expect((await b.listPresets()).map((p) => p.name).sort()).toEqual(['Keep', 'Newer']);
    const clean = P4Storage.memory();
    await clean.importVault(file, 'merge');
    expect(await clean.listPresets()).toEqual(await a.listPresets());
    expect((await clean.getSettings()).locale).toBe('pt-BR');
    await b.importVault(file, 'replace');
    expect((await b.listPresets()).map((p) => p.name)).toEqual(['Weekly']);
  });
});

describe('No-PII allowlist', () => {
  const base = {
    schema: 'p4lottery.vault',
    version: 1,
    exportedAt: 1,
    presets: [{ id: 'a', kind: 'ticket', gameSlug: 'br/mega-sena', name: 'Seat 1', updatedAt: 1, data: { tickets: [] } }],
    settings: {},
  };
  it('rejects Vault JSON containing an email field', () => {
    const bad = { ...base, presets: [{ ...base.presets[0], data: { tickets: [], email: 'someone@example.com' } }] };
    expect(() => P4Storage.parseVault(JSON.stringify(bad))).toThrow(SchemaError);
    try {
      P4Storage.parseVault(JSON.stringify(bad));
    } catch (e) {
      expect((e as SchemaError).findings.some((x) => x.path.endsWith('.email'))).toBe(true);
    }
  });
  it.each(['fullName', 'birthDate', 'cpf', 'phone', 'address', 'bankroll'])('rejects the %s key at any depth', (key) => {
    const bad = { ...base, settings: { nested: { [key]: 'x' } } };
    expect(() => P4Storage.parseVault(JSON.stringify(bad))).toThrow(SchemaError);
  });
  it('rejects PII-looking values in names and strips unknown keys', () => {
    const named = { ...base, presets: [{ ...base.presets[0], name: 'call 5511 98765 4321' }] };
    expect(() => P4Storage.parseVault(JSON.stringify(named))).toThrow(SchemaError);
    const extra = { ...base, presets: [{ ...base.presets[0], data: { tickets: [], unknownField: 1 } }] };
    const r = P4Storage.parseVault(JSON.stringify(extra));
    expect(r.stripped).toEqual(['a.unknownField']);
    expect((r.vault.presets[0]!.data as any).unknownField).toBeUndefined();
  });
  it('syndicate alias validation', async () => {
    const { isSafeAlias } = await import('../src/storage/pii');
    expect(isSafeAlias('Seat 1')).toBe(true);
    expect(isSafeAlias('jane@example.com')).toBe(false);
    expect(isSafeAlias('123456789')).toBe(false);
  });
});

describe('URL pack', () => {
  const pack = { v: 1 as const, slug: 'us/powerball', tickets: [{ pools: [[1, 2, 3, 4, 5], [6]] }], label: 'Seat 1' };
  it('round-trips through #v1= base64url', () => {
    const e = encodeUrlPack(pack);
    expect(e.ok).toBe(true);
    if (e.ok) {
      expect(e.hash.startsWith('#v1=')).toBe(true);
      expect(decodeUrlPack(e.hash)).toEqual(pack);
      expect(/^[A-Za-z0-9_-]+$/.test(e.hash.slice(4))).toBe(true);
    }
  });
  it('over 4 KB: no hash is produced', () => {
    const big = { ...pack, tickets: Array.from({ length: 200 }, () => ({ pools: [Array.from({ length: 50 }, (_, i) => i + 1)] })) };
    const e = encodeUrlPack(big);
    expect(e).toMatchObject({ ok: false, reason: 'TOO_LARGE' });
    expect((e as any).bytes).toBeGreaterThan(URL_PACK_MAX_BYTES);
  });
  it('rejects PII and unknown games on decode', () => {
    const evil = { ...pack, email: 'x@y.zz' };
    expect(encodeUrlPack(evil as any)).toMatchObject({ ok: false, reason: 'PII' });
    expect(() => decodeUrlPack('#v1=' + Buffer.from(JSON.stringify({ v: 1, slug: 'xx/none', tickets: [] })).toString('base64url'))).toThrow(SchemaError);
  });
});

describe('CSV / JSON import', () => {
  it('parses CSV with header, validates counts and ranges', () => {
    const csv = 'contest,date,n1,n2,n3,n4,n5,n6\n1,11/03/1996,4,5,30,33,41,52\n2,18/03/1996,9,37,39,41,43,49\n3,25/03/1996,9,99,1,2,3,4\n';
    const r = parseCsv(csv, f.rules);
    expect(r.records.length).toBe(2);
    expect(r.records[0]!.date).toBe('1996-03-11');
    expect(r.errors.join()).toMatch(/outside pool/);
  });
  it('parses headerless date-first CSV with generated ids', () => {
    const r = parseCsv('2020-01-04;1;2;3;4;5;6\n2020-01-08;7;8;9;10;11;12\n', f.rules);
    expect(r.autoIds).toBe(true);
    expect(r.records.map((x) => x.contestId)).toEqual([1, 2]);
  });
  it('parses JSON draws and multi-draw Dupla Sena shape', () => {
    const dupla = JSON.parse(readRules('br-dupla-sena'));
    const ok = parseJson(JSON.stringify([{ contestId: 5, date: '2024-01-02', draws: [{ pools: [[1, 2, 3, 4, 5, 6]] }, { pools: [[7, 8, 9, 10, 11, 12]] }] }]), dupla);
    expect(ok.errors).toEqual([]);
    expect(ok.records[0]!.draws.length).toBe(2);
    const flat = parseDrawFile('contest,date,a,b,c,d,e,f,g,h,i,j,k,l\n5,2024-01-02,1,2,3,4,5,6,7,8,9,10,11,12\n', 'x.csv', dupla);
    expect(flat.records[0]!.draws[1]!.pools[0]).toEqual([7, 8, 9, 10, 11, 12]);
  });
  it('Lotomania accepts 00 and rejects out-of-range', () => {
    const lm = loadFixture('br-lotomania').rules;
    const row = Array.from({ length: 20 }, (_, i) => String(i * 5).padStart(2, '0')).join(',');
    expect(parseCsv(`1,2024-01-02,${row}\n`, lm).errors).toEqual([]);
    expect(parseCsv(`1,2024-01-02,${row.replace('00', '100')}\n`, lm).errors.length).toBe(1);
  });
  it('rejects malformed JSON and empty files', () => {
    expect(parseJson('not json', f.rules).errors).toEqual(['Invalid JSON']);
    expect(parseCsv('', f.rules).errors.length).toBe(1);
  });
});

import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
function readRules(n: string) {
  return readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'public', 'data', 'rules', `${n}.json`), 'utf-8');
}
