import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { afterAll, describe, expect, it } from 'vitest';
import type { CoveringDesignV1 } from '../src/contracts';
import { verifyCovering } from '../src/engine';

const here = dirname(fileURLToPath(import.meta.url));
const webDir = join(here, '..');
const script = join(webDir, 'scripts', 'build-covering-designs.mjs');
const shipped = join(webDir, 'public', 'data', 'covering');
const scratch = mkdtempSync(join(tmpdir(), 'p4-covering-'));
afterAll(() => rmSync(scratch, { recursive: true, force: true }));

interface IndexEntry {
  v: number;
  k: number;
  t: number;
  m: number;
  size: number;
  source: string;
  recordSize?: number;
}
interface Index {
  version: number;
  designs: IndexEntry[];
  hashes: Record<string, string>;
}

function compile(name: string, recordsDir = '') {
  const out = join(scratch, 'out', name);
  execFileSync(process.execPath, [script], {
    env: { ...process.env, COVERING_OUT_DIR: out, COVERING_RECORDS_DIR: recordsDir },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  const index = JSON.parse(readFileSync(join(out, 'index.json'), 'utf-8')) as Index;
  const tables = new Map<number, CoveringDesignV1[]>();
  for (const k of new Set(index.designs.map((d) => d.k)))
    tables.set(k, JSON.parse(readFileSync(join(out, `k${k}.json`), 'utf-8')).designs);
  return { out, index, tables };
}

const find = (tables: Map<number, CoveringDesignV1[]>, v: number, k: number, t: number, m: number) =>
  tables.get(k)?.find((d) => d.v === v && d.t === t && d.m === m);

describe('covering design compiler (Story 8.1)', () => {
  const base = compile('base');

  it('emits only verified, 0-based, sorted CoveringDesignV1 tables that match the index', () => {
    expect(base.index.version).toBe(1);
    let n = 0;
    for (const e of base.index.designs) {
      const d = find(base.tables, e.v, e.k, e.t, e.m)!;
      expect(d, `C(${e.v},${e.k},${e.t},${e.m})`).toBeDefined();
      expect(d.schema).toBe('p4lottery.covering-design');
      expect(d.version).toBe(1);
      expect(d.verified).toBe(true);
      expect(d.source).toBe('generated-verified');
      expect(e.source).toBe(d.source);
      expect(e.size).toBe(d.blocks.length);
      for (const b of d.blocks) {
        expect(b).toHaveLength(d.k);
        expect(b.every((x, i) => Number.isInteger(x) && x >= 0 && x < d.v && (i === 0 || x > b[i - 1]))).toBe(true);
      }
      expect(new Set(d.blocks.map((b) => b.join(','))).size).toBe(d.blocks.length);
      const r = verifyCovering(d, 1_000_000);
      expect(r.ok && r.exhaustive, `C(${d.v},${d.k},${d.t},${d.m})`).toBe(true);
      n++;
    }
    expect(n).toBeGreaterThan(100);
  });

  it('covers the Mega-Sena (k=6), Powerball primary (k=5) and Lotofácil (k=15) archetypes', () => {
    const ks = new Set(base.index.designs.map((d) => d.k));
    for (const k of [5, 6, 15]) expect(ks.has(k), `k=${k}`).toBe(true);
    expect(find(base.tables, 12, 6, 4, 6)).toBeDefined();
    expect(find(base.tables, 17, 15, 14, 15)).toBeDefined();
  });

  it('is deterministic: two runs produce byte-identical files', () => {
    const again = compile('again');
    const names = readdirSync(base.out).sort();
    expect(readdirSync(again.out).sort()).toEqual(names);
    for (const f of names) expect(readFileSync(join(again.out, f)).equals(readFileSync(join(base.out, f))), f).toBe(true);
  });

  it('shipped tables are current (regenerate with `npm run data` when the presets change)', () => {
    for (const f of readdirSync(base.out).filter((n) => /^(index|k\d+)\.json$/.test(n)))
      expect(readFileSync(join(shipped, f)).equals(readFileSync(join(base.out, f))), f).toBe(true);
  });

  it('keeps the shipped tables far below the GitHub Pages 1 GB site limit', () => {
    const total = readdirSync(shipped).reduce((s, f) => s + statSync(join(shipped, f)).size, 0);
    expect(total).toBeLessThan(5 * 1024 * 1024);
  });

  it('ingests verified MIT components, annotates recordSize, and skips bad components', () => {
    const rec = join(scratch, 'records');
    const comps = join(rec, 'derived', 'components');
    mkdirSync(comps, { recursive: true });
    mkdirSync(join(rec, 'data'), { recursive: true });
    // C(6,4,3,4): the three complements of a perfect pair matching. 1-based, as in La Jolla files.
    const good = '1 2 3 4\n1 2 5 6\n3 4 5 6\n';
    // Valid cover text, but its sha1 does not match components.tsv -> skipped.
    const tampered = '1 2 3 4 5\n';
    // Incomplete cover for C(8,4,3,4), no sha1 listed -> fails exhaustive verification -> skipped.
    const broken = '1 2 3 4\n5 6 7 8\n';
    writeFileSync(join(comps, 'C_6_4_3_4_3.txt'), good);
    writeFileSync(join(comps, 'C_7_5_3_5_1.txt'), tampered);
    writeFileSync(join(comps, 'C_8_4_3_4_2.txt'), broken);
    const sha1 = (t: string) => createHash('sha1').update(t).digest('hex');
    const row = (name: string, sum: string) => [name, '', '', '', '', '', '', sum].join('\t');
    writeFileSync(
      join(rec, 'data', 'components.tsv'),
      ['name\t.\t.\t.\t.\t.\t.\tsha1', row('C_6_4_3_4_3.txt', sha1(good)), row('C_7_5_3_5_1.txt', sha1('other\n'))].join('\n'),
    );
    writeFileSync(join(rec, 'data', 'search_lottery.tsv'), ['v\tk\tt\tm\tx\tours', '6\t4\t3\t4\t0\t3', '8\t4\t3\t4\t0\t7'].join('\n'));
    // `search_plain.tsv` rows are plain C(v,k,t) designs (m = t); `derived.tsv` rows lead with an id column.
    writeFileSync(join(rec, 'data', 'search_plain.tsv'), ['v\tk\tt\tx\tours', '7\t5\t3\t0\t5'].join('\n'));
    writeFileSync(join(rec, 'data', 'derived.tsv'), ['id\tv\tk\tt\tm\tx\tours', 'd1\t10\t4\t3\t4\t0\t16'].join('\n'));

    const r = compile('with-records', rec);
    const ingested = find(r.tables, 6, 4, 3, 4)!;
    expect(ingested.source).toBe('mit-records');
    expect(ingested.verified).toBe(true);
    expect(ingested.blocks).toEqual([[0, 1, 2, 3], [0, 1, 4, 5], [2, 3, 4, 5]]);
    expect(ingested.recordSize).toBe(3);
    // Skipped components fall back to a generated, exhaustively verified design.
    for (const [v, k, t, m] of [[7, 5, 3, 5], [8, 4, 3, 4]]) {
      const d = find(r.tables, v, k, t, m)!;
      expect(d.source, `C(${v},${k},${t},${m})`).toBe('generated-verified');
      expect(verifyCovering(d, 1_000_000).ok).toBe(true);
    }
    expect(find(r.tables, 8, 4, 3, 4)!.recordSize).toBe(7);
    expect(find(r.tables, 7, 5, 3, 5)!.recordSize).toBeUndefined();
    expect(find(r.tables, 10, 4, 3, 4)!.recordSize).toBe(16);
    expect(find(r.tables, 7, 5, 3, 3)!.recordSize).toBe(5);
    expect(r.index.designs.find((e) => e.v === 6 && e.k === 4 && e.t === 3 && e.m === 4)).toMatchObject({
      source: 'mit-records',
      size: 3,
      recordSize: 3,
    });
  });
});
