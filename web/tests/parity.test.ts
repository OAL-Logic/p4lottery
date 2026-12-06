import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import { ARCHETYPE_PIPELINE, GAME_PIPELINES, gameName, loadManifest, runArchetypesParity, runMathParity, runParity, verifyManifest, type ParityRow } from './parity-core';
import { ARCHETYPES } from './helpers';

/**
 * Thin vitest wrapper over `parity-core.ts`. The same comparator backs `npm run parity`
 * (`scripts/run-parity-ci.ts`). Golden values come from `scripts/export_web_data.py`.
 */
function expectOk(row: ParityRow | undefined, what: string) {
  expect(row, `${what}: row missing`).toBeDefined();
  expect(row!.ok, `${row!.game} ${row!.pipeline} ${row!.label}: max diff ${row!.maxDiff}`).toBe(true);
}

describe('parity manifest', () => {
  it('lists the four archetypes with the 1e-9 tolerance', () => {
    const m = loadManifest();
    expect(m.tolerance).toBeLessThanOrEqual(1e-9);
    expect(m.games.map((g) => gameName(g.file)).sort()).toEqual([...ARCHETYPES].sort());
  });

  it('matches the SHA-256 and draw count of every fixture file', () => {
    for (const row of verifyManifest()) expectOk(row, 'manifest');
  });
});

describe('math grid: chi-square tail and log-gamma vs scipy / math.lgamma', () => {
  const rows = runMathParity();
  it.each(rows.map((r) => r.pipeline))('%s', (pipeline) => expectOk(rows.find((r) => r.pipeline === pipeline), pipeline));
});

describe.each(ARCHETYPES)('Python golden master parity: %s', (name) => {
  let rows: ParityRow[] = [];
  beforeAll(async () => {
    rows = await runParity(name);
  });

  it('runs exactly the expected pipelines', () => {
    expect(rows.map((r) => r.pipeline)).toEqual([...GAME_PIPELINES]);
  });

  it.each(GAME_PIPELINES)('%s matches Python within tolerance', (pipeline) => {
    expectOk(rows.find((r) => r.pipeline === pipeline), pipeline);
  });
});

describe('ever-won archetypes: multi-draw, categorical and bonus pool with eras', () => {
  const rows = runArchetypesParity();
  it('keeps the manifest at four games and covers the three extra archetypes', () => {
    expect(loadManifest().games).toHaveLength(4);
    expect(rows.filter((r) => r.pipeline === ARCHETYPE_PIPELINE).map((r) => r.game)).toEqual(['br-dupla-sena', 'br-dia-de-sorte', 'eu-euro-millions']);
  });
  it.each(rows.map((r) => `${r.game} ${r.pipeline}`))('%s matches Python', (label) => {
    expectOk(rows.find((r) => `${r.game} ${r.pipeline}` === label), label);
  });
});

describe('drift and tamper detection', () => {
  const src = fileURLToPath(new URL('./fixtures', import.meta.url));
  const withCopy = async (fn: (dir: string) => Promise<void> | void) => {
    const dir = mkdtempSync(join(tmpdir(), 'p4-parity-'));
    try {
      cpSync(src, dir, { recursive: true });
      await fn(dir);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  };

  it('flags a fixture file whose hash differs from the manifest', async () => {
    await withCopy((dir) => {
      const file = join(dir, 'br-mega-sena.json');
      writeFileSync(file, readFileSync(file, 'utf-8').replace('"chi2":', '"chi2": '));
      const bad = verifyManifest(dir).filter((r) => !r.ok);
      expect(bad.map((r) => r.game)).toEqual(['br-mega-sena']);
      expect(bad[0]!.label).toContain('sha256');
    });
  });

  it('flags a manifest whose tolerance exceeds 1e-9 even when >= 1', async () => {
    await withCopy((dir) => {
      const manifestPath = join(dir, 'parity-fixture.v1.json');
      const m = JSON.parse(readFileSync(manifestPath, 'utf-8'));
      m.tolerance = 1;
      writeFileSync(manifestPath, JSON.stringify(m));
      const bad = verifyManifest(dir).filter((r) => !r.ok);
      expect(bad.map((r) => r.pipeline)).toEqual(['manifest']);
      expect(bad[0]!.label).toBe('tolerance <= 1e-9');
    });
  });

  it('flags a golden hit date that differs, in the main and the archetype fixture', async () => {
    await withCopy(async (dir) => {
      const file = join(dir, 'br-mega-sena.json');
      const f = JSON.parse(readFileSync(file, 'utf-8'));
      const key = Object.keys(f.golden.everWon[0].hitsByTier)[0]!;
      f.golden.everWon[0].hitsByTier[key][0][1] = '1999-01-01';
      writeFileSync(file, JSON.stringify(f));
      const rows = await runParity('br-mega-sena', dir);
      expect(rows.filter((r) => !r.ok).map((r) => `${r.pipeline}:${r.label}`)).toEqual(['ever-won:ticket[0].hitsByTier']);

      const afile = join(dir, 'ever-won-archetypes.v1.json');
      const a = JSON.parse(readFileSync(afile, 'utf-8'));
      a.games[0].golden[0].hitsByTier['0+0'][0][2] = 1;
      writeFileSync(afile, JSON.stringify(a));
      const bad = runArchetypesParity(dir).filter((r) => !r.ok);
      expect(bad.map((r) => `${r.game}:${r.label}`)).toEqual(['br-dupla-sena:ticket[0].hitsByTier']);
    });
  });

  it('flags a golden value that differs by more than the tolerance', async () => {
    await withCopy(async (dir) => {
      const file = join(dir, 'br-lotofacil.json');
      const f = JSON.parse(readFileSync(file, 'utf-8'));
      f.golden.analyze.pools[0].chi2 += 1e-3;
      f.golden.slices.windows[0].freq[0] += 1;
      writeFileSync(file, JSON.stringify(f));
      const rows = await runParity('br-lotofacil', dir);
      const failed = rows.filter((r) => !r.ok).map((r) => `${r.pipeline}:${r.label}`);
      expect(failed).toEqual(['analyze:pools[0].chi2', 'slices.window:window=20.freq']);
    });
  });
});
