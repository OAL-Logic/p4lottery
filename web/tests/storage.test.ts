import 'fake-indexeddb/auto';
import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  MAX_IMPORT_BYTES,
  MAX_IMPORT_ROWS,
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

describe('P4Storage draw import (bounds, partial rows, codes)', () => {
  const ms = loadFixture('br-mega-sena').rules;
  const lf = loadFixture('br-lotofacil').rules;
  const pb = loadFixture('us-powerball').rules;
  const msRow = (i: number) => `${i},2024-01-${String((i % 28) + 1).padStart(2, '0')},1,2,3,4,5,${6 + (i % 50)}`;
  const lfRow = (i: number) => `${i};${String((i % 28) + 1).padStart(2, '0')}/02/2024;${Array.from({ length: 15 }, (_, j) => j + 1).join(';')}`;
  const pbItem = (i: number) => ({ contestId: i, date: `2024-03-${String((i % 28) + 1).padStart(2, '0')}`, numbers: [1, 2, 3, 4, 5], bonus: [(i % 26) + 1] });

  it.each([
    ['Mega-Sena CSV', ms, 'h.csv', 'contest,date,a,b,c,d,e,f\n' + 'x'.repeat(10)],
    ['Lotofácil CSV', lf, 'h.csv', 'x'],
    ['Powerball JSON', pb, 'h.json', '[]'],
  ])('%s: over MAX_IMPORT_BYTES -> TOO_LARGE (declared or measured size)', async (_n, rules, name, text) => {
    const s = P4Storage.memory();
    expect(await s.importDrawFile(rules, text, name, MAX_IMPORT_BYTES + 1)).toMatchObject({ ok: false, code: 'TOO_LARGE' });
    expect(await s.getGame(rules.slug)).toBeUndefined();
  });
  it('measures the byte size when none is given', async () => {
    const s = P4Storage.memory();
    const big = 'é'.repeat(MAX_IMPORT_BYTES / 2 + 1); // 2 bytes each in UTF-8
    expect(await s.importDrawFile(ms, big, 'big.csv')).toMatchObject({ ok: false, code: 'TOO_LARGE' });
  });

  it('too many rows -> TOO_MANY_ROWS for CSV lines and JSON items; the header does not count', async () => {
    const s = P4Storage.memory();
    const header = 'contest,date,a,b,c,d,e,f';
    const atLimit = [header, ...Array.from({ length: MAX_IMPORT_ROWS }, (_, i) => msRow(i + 1))].join('\n');
    expect(await s.importDrawFile(ms, atLimit, 'limit.csv')).toMatchObject({ ok: true, n: MAX_IMPORT_ROWS });
    const csv = [header, ...Array.from({ length: MAX_IMPORT_ROWS + 1 }, (_, i) => msRow(i + 1))].join('\n');
    expect(await s.importDrawFile(ms, csv, 'many.csv')).toMatchObject({ ok: false, code: 'TOO_MANY_ROWS', rows: MAX_IMPORT_ROWS + 1 });
    const json = JSON.stringify(Array.from({ length: MAX_IMPORT_ROWS + 1 }, () => 0));
    expect(await s.importDrawFile(pb, json, 'many.json')).toMatchObject({ ok: false, code: 'TOO_MANY_ROWS', rows: MAX_IMPORT_ROWS + 1 });
    // short-circuits before per-row parsing even when every item lacks numbers (no O(N^2) hang)
    const missingNums = JSON.stringify(Array.from({ length: MAX_IMPORT_ROWS + 1 }, (_, i) => ({ contestId: i + 1, date: '2024-01-01' })));
    expect(await s.importDrawFile(pb, missingNums, 'many-obj.json')).toMatchObject({ ok: false, code: 'TOO_MANY_ROWS', rows: MAX_IMPORT_ROWS + 1 });
    expect(await s.getGame(pb.slug)).toBeUndefined();
  });

  it.each([
    ['Mega-Sena', ms, 'p.csv', () => ['contest,date,a,b,c,d,e,f', ...Array.from({ length: 8 }, (_, i) => msRow(i + 1)), '9,2024-02-01,1,2,3,4,5,99', '10,not-a-date,1,2,3,4,5,6'].join('\n')],
    ['Lotofácil', lf, 'p.csv', () => [...Array.from({ length: 8 }, (_, i) => lfRow(i + 1)), '9;10/03/2024;1;2;3', '10;11/03/2024;' + Array.from({ length: 15 }, (_, j) => j + 20).join(';')].join('\n')],
    ['Powerball', pb, 'p.json', () => JSON.stringify([...Array.from({ length: 8 }, (_, i) => pbItem(i + 1)), { ...pbItem(9), bonus: [99] }, { contestId: 10, date: 'x', numbers: [1, 2, 3, 4, 5], bonus: [1] }])],
  ])('%s: 10 rows, 2 invalid -> stores 8 and lists the errors', async (_n, rules, name, make) => {
    const s = P4Storage.memory();
    const r = await s.importDrawFile(rules, make(), name);
    expect(r).toMatchObject({ ok: true, n: 8, rejected: 2, lastId: 8 });
    expect(r.errors.length).toBe(2);
    expect((await s.getGame(rules.slug))!).toMatchObject({ lastContestId: 8, source: 'import' });
  });

  it.each([
    ['Mega-Sena', ms, 'bad.csv', 'contest,date,a,b,c,d,e,f\n1,2024-01-01,1,2,3\n2,2024-01-02,1,1,1,1,1,1\n', 2],
    ['Lotofácil', lf, 'empty.csv', '', 0],
    ['Powerball', pb, 'bad.json', '{"draws":[{"contestId":1,"date":"2024-01-01","numbers":[99,1,2,3,4],"bonus":[1]}]}', 1],
  ])('%s: nothing valid -> NO_DRAWS with errors and examined row count', async (_n, rules, name, text, rows) => {
    const s = P4Storage.memory();
    const r = await s.importDrawFile(rules, text, name);
    expect(r).toMatchObject({ ok: false, code: 'NO_DRAWS', rows });
    expect(r.errors.length).toBeGreaterThan(0);
    expect(await s.getGame(rules.slug)).toBeUndefined();
  });

  it('import overrides newer stored data (explicit user override)', async () => {
    const s = P4Storage.memory();
    await s.acceptSnapshot(f.rules, records, 'official');
    const r = await s.importDrawFile(ms, ['contest,date,a,b,c,d,e,f', msRow(1), msRow(2)].join('\n'), 'old.csv');
    expect(r).toMatchObject({ ok: true, n: 2, lastId: 2 });
    expect((await s.getGame(ms.slug))!.lastContestId).toBe(2);
  });
});

describe('P4Storage.loadGame (sole draw loader)', () => {
  afterEach(() => vi.unstubAllGlobals());
  const wire = (recs: typeof records) => ({ slug: f.rules.slug, source: 'official', generatedAt: '2026-12-01T00:00:00Z', draws: recs.map((r) => [r.contestId, r.date, r.draws.map((d) => d.pools)]) });
  const stubFetch = (body: unknown, ok = true) => {
    const fn = vi.fn(async () => ({ ok, status: ok ? 200 : 503, json: async () => body }));
    vi.stubGlobal('fetch', fn);
    return fn;
  };

  it('accepts the bundled snapshot on first load', async () => {
    const fn = stubFetch(wire(records));
    const s = P4Storage.memory();
    const r = await s.loadGame(f.rules);
    expect(fn).toHaveBeenCalledWith(expect.stringMatching(/data\/draws\/br-mega-sena\.json$/));
    expect(r.rejected).toBeUndefined();
    expect(r.game!.lastContestId).toBe(3003);
  });
  it('rejects an older bundled snapshot and keeps stored data', async () => {
    const s = P4Storage.memory();
    await s.acceptSnapshot(f.rules, records, 'official');
    stubFetch(wire(records.slice(0, 50)));
    const r = await s.loadGame(f.rules);
    expect(r.rejected).toEqual({ incoming: records[49]!.contestId, stored: 3003 });
    expect(r.game!.lastContestId).toBe(3003);
  });
  it('falls back to stored data when the feed fails (HTTP 503 or offline rejection)', async () => {
    const s = P4Storage.memory();
    await s.acceptSnapshot(f.rules, records, 'official');
    stubFetch(null, false);
    const httpFail = await s.loadGame(f.rules);
    expect(httpFail.rejected).toBeUndefined();
    expect(httpFail.game!.lastContestId).toBe(3003);
    expect(httpFail.game!.draws.n).toBe(records.length);

    vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('offline'); }));
    const netFail = await s.loadGame(f.rules);
    expect(netFail.rejected).toBeUndefined();
    expect(netFail.game!.lastContestId).toBe(3003);

    const empty = P4Storage.memory();
    expect(await empty.loadGame(f.rules)).toEqual({ game: null });
  });
});

describe('layering: UI never loads draws itself', () => {
  it('no file under src/ui references fetchDraws, parseDrawFile, parseCsv, parseJson or fetch(', async () => {
    const { readdirSync, statSync } = await import('node:fs');
    const uiDir = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'ui');
    const walk = (d: string): string[] => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]));
    const files = walk(uiDir).filter((p) => /\.(ts|tsx)$/.test(p));
    expect(files.length).toBeGreaterThan(0);
    for (const p of files) {
      const src = readFileSync(p, 'utf-8');
      for (const banned of ['fetchDraws', 'parseDrawFile', 'parseCsv', 'parseJson']) expect(src.includes(banned), `${p} uses ${banned}`).toBe(false);
      expect(/\bfetch\(/.test(src), `${p} calls fetch(`).toBe(false);
    }
  });
});

describe('Settings import feedback helpers', () => {
  it('lists the first 5 row errors plus the remaining count', async () => {
    const { errorPreview } = await import('../src/ui/views/Settings');
    const errs = Array.from({ length: 8 }, (_, i) => `line ${i + 2}: invalid date`);
    expect(errorPreview(errs)).toEqual({ shown: errs.slice(0, 5), more: 3 });
    expect(errorPreview(errs.slice(0, 2))).toEqual({ shown: errs.slice(0, 2), more: 0 });
  });
  it('refuses an over-size file before it is read', async () => {
    const { exceedsImportBytes, importSelectedFile } = await import('../src/ui/views/Settings');
    expect(exceedsImportBytes(MAX_IMPORT_BYTES)).toBe(false);
    expect(exceedsImportBytes(MAX_IMPORT_BYTES + 1)).toBe(true);

    const readSpy = vi.fn(async () => 'should-not-be-read');
    const importSpy = vi.fn(async () => ({ ok: true as const, n: 1, rejected: 0, lastId: 1, errors: [] }));
    const big = await importSelectedFile({ size: MAX_IMPORT_BYTES + 1, name: 'huge.csv', text: readSpy }, importSpy);
    expect(big).toEqual({ ok: false, code: 'TOO_LARGE', errors: [], bytes: MAX_IMPORT_BYTES + 1 });
    expect(readSpy).not.toHaveBeenCalled();
    expect(importSpy).not.toHaveBeenCalled();

    const smallRead = vi.fn(async () => '1,2024-01-01,1,2,3,4,5,6');
    await importSelectedFile({ size: 24, name: 'ok.csv', text: smallRead }, importSpy);
    expect(smallRead).toHaveBeenCalledTimes(1);
    expect(importSpy).toHaveBeenCalledWith('1,2024-01-01,1,2,3,4,5,6', 'ok.csv', 24);
  });
});

describe('Settings import feedback mapping', () => {
  it('maps every outcome code and a success to localized text across all 5 locales, never a raw key', async () => {
    const { importFeedback } = await import('../src/ui/views/Settings');
    const { createI18n, makeFormatter } = await import('../src/i18n');
    const { LAUNCH_LOCALES } = await import('../src/contracts');
    const codes = ['TOO_LARGE', 'TOO_MANY_ROWS', 'NO_DRAWS', 'STALE_CONTEST', 'NOT_READY'] as const;
    for (const loc of LAUNCH_LOCALES) {
      const t = createI18n(loc).t;
      const fmt = makeFormatter(loc, 'USD');
      for (const code of codes) {
        const fb = importFeedback({ ok: false, code, errors: code === 'NO_DRAWS' ? ['line 2: invalid date'] : [], rows: code === 'NO_DRAWS' ? 3 : undefined }, t, fmt);
        expect(fb.failure, `${loc}:${code}`).toBeTruthy();
        expect(fb.failure, `${loc}:${code}`).not.toContain('settings.');
        expect(fb.failure, `${loc}:${code}`).not.toContain('{{');
        expect(fb.msg).toBe('');
        expect(fb.rejected).toBe(code === 'NO_DRAWS' ? 3 : 0);
      }
      expect(t('settings.importRejected', { n: '1' }), loc).not.toContain('settings.');
      expect(t('settings.importMore', { n: '3' }), loc).not.toContain('settings.');
    }
    const t = createI18n('en-US').t;
    const fmt = makeFormatter('en-US', 'USD');
    expect(importFeedback({ ok: false, code: 'TOO_LARGE', errors: [] }, t, fmt).failure).toContain('5 MiB');
    expect(importFeedback({ ok: false, code: 'TOO_MANY_ROWS', errors: [] }, t, fmt).failure).toContain('50,000');
    const ok = importFeedback({ ok: true, n: 1234, rejected: 2, lastId: 3003, errors: ['line 4: invalid date', 'line 9: invalid date'] }, t, fmt);
    expect(ok).toEqual({ msg: 'Imported 1,234 draws. Last contest #3003.', failure: '', rejected: 2, errors: ['line 4: invalid date', 'line 9: invalid date'] });
    expect(t('settings.importRejected', { n: '1' })).toBe('Rejected rows: 1');
  });
});

describe('scanPii and random preset ids', () => {
  it('does not flag a UUID `id` whose digit run looks like a phone or CPF number', async () => {
    const { scanPii } = await import('../src/storage/pii');
    const lookalike = ['12345678-1234-4abc-8def-123456789012', '30451289-3b6c-4d5e-9f01-0a1b2c3d4e5f'];
    for (const id of lookalike) expect(scanPii({ presets: [{ id, name: 'Seat 1' }] })).toEqual([]);
  });

  it('still flags the same digits in any other field and non-UUID ids', async () => {
    const { scanPii } = await import('../src/storage/pii');
    expect(scanPii({ presets: [{ id: '12345678-1234', name: 'x' }] }).map((f) => f.path)).toEqual(['$.presets[0].id']);
    expect(scanPii({ presets: [{ id: 'a', name: '12345678-1234-4abc-8def-123456789012' }] }).map((f) => f.path)).toEqual(['$.presets[0].name']);
  });
});
