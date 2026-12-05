import { spawnSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { MANIFEST_FILE, fileSha256 } from './parity-core';

const webDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const fixtures = join(webDir, 'tests', 'fixtures');
let temp = '';

function runner(dir: string) {
  const r = spawnSync(process.execPath, ['--experimental-strip-types', 'scripts/run-parity-ci.ts'], {
    cwd: webDir,
    env: { ...process.env, P4_PARITY_FIXTURES: dir },
    encoding: 'utf-8',
  });
  const stdout = r.stdout ?? '';
  const stderr = r.stderr ?? '';
  return { status: r.status, error: r.error, stdout, stderr, out: `${stdout}\n${stderr}` };
}

beforeAll(() => {
  temp = mkdtempSync(join(tmpdir(), 'p4-parity-'));
});

afterAll(() => {
  if (temp) rmSync(temp, { recursive: true, force: true });
});

describe('npm run parity (process level)', () => {
  it('exits 0 on the committed fixtures', () => {
    const r = runner(fixtures);
    expect(r.error).toBeUndefined();
    expect(r.status, r.out).toBe(0);
  });

  it('exits 1 and reports game, pipeline and label on stderr when a golden value drifts (valid hash)', () => {
    const dir = join(temp, 'drift');
    cpSync(fixtures, dir, { recursive: true });
    const file = join(dir, 'br-lotofacil.json');
    const f = JSON.parse(readFileSync(file, 'utf-8'));
    f.golden.analyze.pools[0].chi2 += 1e-3;
    writeFileSync(file, JSON.stringify(f));
    const manifestPath = join(dir, MANIFEST_FILE);
    const manifest = JSON.parse(readFileSync(manifestPath, 'utf-8'));
    const entry = manifest.games.find((g: { file: string }) => g.file === 'br-lotofacil.json');
    entry.sha256 = fileSha256(file);
    writeFileSync(manifestPath, JSON.stringify(manifest));
    const r = runner(dir);
    expect(r.error).toBeUndefined();
    expect(r.status, r.out).toBe(1);
    expect(r.stdout).toContain('br-lotofacil');
    expect(r.stderr).toContain('br-lotofacil / analyze / pools[0].chi2');
    expect(r.stderr).not.toContain('manifest.sha256');
  });

  it('exits 1 and names the file on stderr when a fixture hash is tampered', () => {
    const dir = join(temp, 'tamper');
    cpSync(fixtures, dir, { recursive: true });
    const file = join(dir, 'br-mega-sena.json');
    writeFileSync(file, readFileSync(file, 'utf-8').replace('"chi2":', '"chi2": '));
    const r = runner(dir);
    expect(r.error).toBeUndefined();
    expect(r.status, r.out).toBe(1);
    expect(r.stderr).toContain('br-mega-sena / manifest.sha256 / br-mega-sena.json sha256');
  });
});
