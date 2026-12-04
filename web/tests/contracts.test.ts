import { spawnSync } from 'node:child_process';
import { readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  LAUNCH_SLUGS,
  fromUrlSlug,
  isGameSlug,
  toUrlSlug,
  validateDrawRules,
  type DrawRulesV1,
} from '../src/contracts';
import { publicJson } from './helpers';

const webDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const rulesDir = join(webDir, 'public', 'data', 'rules');
const ruleFiles = readdirSync(rulesDir).filter((f) => f.endsWith('.json') && f !== 'index.json');
const rules = (slug: string) => publicJson<DrawRulesV1>(`rules/${toUrlSlug(slug)}.json`);

describe('slug helpers (registered-list lookup)', () => {
  it('maps registered slugs both ways', () => {
    expect(toUrlSlug('us/powerball')).toBe('us-powerball');
    expect(fromUrlSlug('us-powerball')).toBe('us/powerball');
    for (const s of LAUNCH_SLUGS) expect(fromUrlSlug(toUrlSlug(s))).toBe(s);
  });

  it('throws on unregistered or malformed slugs and names them', () => {
    expect(() => toUrlSlug('xx/nope')).toThrow(Error);
    expect(() => toUrlSlug('xx/nope')).toThrow(/xx\/nope/);
    expect(() => toUrlSlug('us-powerball')).toThrow(/us-powerball/);
    expect(() => toUrlSlug('')).toThrow();
  });

  it('returns null for unknown or malformed URL slugs', () => {
    expect(fromUrlSlug('us-nope')).toBeNull();
    expect(fromUrlSlug('br-mega/sena')).toBeNull();
    expect(fromUrlSlug('us/powerball')).toBeNull();
    expect(fromUrlSlug('')).toBeNull();
  });

  it('isGameSlug accepts only registered canonical slugs', () => {
    expect(isGameSlug('br/lotomania')).toBe(true);
    expect(isGameSlug('br-lotomania')).toBe(false);
    expect(isGameSlug('xx/nope')).toBe(false);
    expect(isGameSlug(42)).toBe(false);
  });
});

describe('plain Node loads the contracts file (sync-draws.mjs)', () => {
  it('imports src/contracts/index.ts with type stripping', () => {
    const r = spawnSync(
      process.execPath,
      ['--experimental-strip-types', '--input-type=module', '-e', "const m = await import('./src/contracts/index.ts'); console.log(m.toUrlSlug('us/powerball'))"],
      { cwd: webDir, encoding: 'utf-8' },
    );
    expect(r.status, r.stderr).toBe(0);
    expect(r.stdout).toContain('us-powerball');
  });
});

describe('exported DrawRulesV1 files', () => {
  it('has exactly one file per launch slug', () => {
    expect(ruleFiles.sort()).toEqual(LAUNCH_SLUGS.map((s) => `${toUrlSlug(s)}.json`).sort());
  });

  it.each(ruleFiles)('%s is valid and its filename equals toUrlSlug(rules.slug)', (file) => {
    const r = publicJson<DrawRulesV1>(`rules/${file}`);
    expect(validateDrawRules(r)).toEqual([]);
    expect(file).toBe(`${toUrlSlug(r.slug)}.json`);
  });

  it('index.json slugs equal LAUNCH_SLUGS', () => {
    expect(publicJson<{ slugs: string[] }>('rules/index.json').slugs).toEqual([...LAUNCH_SLUGS]);
  });
});

describe('archetype rows', () => {
  it('Lotomania: zero-indexed 00-99, 20 drawn, pick exactly 50', () => {
    const m = rules('br/lotomania').mainPool;
    expect(m).toMatchObject({ min: 0, max: 99, drawCount: 20, minPick: 50, maxPick: 50, zeroPad: 2 });
  });

  it('Powerball: main 1..69 draw 5, one bonus pool 1..26 draw 1', () => {
    const r = rules('us/powerball');
    expect(r.mainPool).toMatchObject({ min: 1, max: 69, drawCount: 5 });
    expect(r.bonusPools).toHaveLength(1);
    expect(r.bonusPools[0]).toMatchObject({ min: 1, max: 26, drawCount: 1 });
  });

  it('Dupla Sena: two draws per event', () => {
    expect(rules('br/dupla-sena').drawsPerEvent).toBe(2);
  });

  it('Dia de Sorte: one categorical month pool with codes 1..12', () => {
    const r = rules('br/dia-de-sorte');
    expect(r.categoricalPools).toHaveLength(1);
    expect(r.categoricalPools[0]!.id).toBe('month');
    expect(r.categoricalPools[0]!.values.map((v) => v.code)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
  });

  it('Lotofacil: high-density 15/25', () => {
    expect(rules('br/lotofacil').mainPool).toMatchObject({ min: 1, max: 25, drawCount: 15 });
  });
});

describe('validateDrawRules', () => {
  const base = () => structuredClone(rules('us/powerball')) as unknown as Record<string, any>;

  it('accepts a valid rules object', () => {
    expect(validateDrawRules(base())).toEqual([]);
  });

  const cases: [string, (r: Record<string, any>) => void, RegExp][] = [
    ['min > max', (r) => (r.mainPool.min = 80), /min 80 > max 69/],
    ['drawCount > pool size', (r) => (r.mainPool.drawCount = 70), /drawCount 70 > pool size 69/],
    ['minPick > maxPick', (r) => (r.mainPool.minPick = 6), /minPick 6 > maxPick 5/],
    ['drawsPerEvent < 1', (r) => (r.drawsPerEvent = 0), /drawsPerEvent/],
    ['unregistered slug', (r) => (r.slug = 'xx/nope'), /xx\/nope/],
    ['bad bonus pool', (r) => (r.bonusPools[0].max = 0), /bonusPools\[0\]: min 1 > max 0/],
    [
      'duplicate categorical code',
      (r) => (r.categoricalPools = [{ id: 'month', labelKey: 'm', values: [{ code: 1, i18nKey: 'a' }, { code: 1, i18nKey: 'b' }] }]),
      /duplicate code 1/,
    ],
  ];

  it.each(cases)('%s -> errors', (_name, mutate, pattern) => {
    const r = base();
    mutate(r);
    const errors = validateDrawRules(r);
    expect(errors.length).toBeGreaterThan(0);
    expect(errors.join('\n')).toMatch(pattern);
  });

  it('never throws on junk input', () => {
    for (const junk of [null, undefined, 42, 'x', [], {}, { mainPool: null, bonusPools: [null], categoricalPools: [null] }]) {
      expect(() => validateDrawRules(junk)).not.toThrow();
      expect(validateDrawRules(junk).length).toBeGreaterThan(0);
    }
  });
});
