/**
 * Python-vs-TypeScript parity runner for CI (`npm run parity`).
 *
 * Loads the shared comparator `tests/parity-core.ts` through Vite SSR (so the engine TypeScript
 * runs unbundled, with no extra dependency), verifies the manifest hashes, runs every pipeline on
 * every golden-master fixture and prints one line per pipeline. Exit code 1 on any hash mismatch
 * or drift above the manifest tolerance.
 *
 * Set `P4_PARITY_FIXTURES=<dir>` to check another fixture directory.
 */
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';
import type { ParityRow } from '../tests/parity-core';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

const server = await createServer({
  root,
  configFile: false,
  logLevel: 'error',
  appType: 'custom',
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
});

let rows: ParityRow[] = [];
let failure: string | null = null;
try {
  const core = await server.ssrLoadModule('/tests/parity-core.ts');
  rows = await core.runParityAll();
} catch (err) {
  failure = (err instanceof Error ? (err.stack || err.message) : String(err)) || 'unknown error';
} finally {
  await server.close();
}

if (failure !== null) {
  console.error(`parity: could not run: ${failure}`);
  process.exit(1);
}
if (rows.length === 0) {
  console.error('parity: no pipelines ran');
  process.exit(1);
}

const fmt = (n: number) => (Number.isFinite(n) ? n.toExponential(2) : 'inf');
const w = (key: keyof ParityRow, min: number) => Math.max(min, ...rows.map((r) => String(r[key]).length));
const wg = w('game', 4);
const wp = w('pipeline', 8);
const wl = Math.min(40, w('label', 5));
console.log(`${'game'.padEnd(wg)}  ${'pipeline'.padEnd(wp)}  ${'checks'.padStart(6)}  ${'max diff'.padStart(9)}  ${'worst label'.padEnd(wl)}  status`);
for (const r of rows) {
  console.log(
    `${r.game.padEnd(wg)}  ${r.pipeline.padEnd(wp)}  ${String(r.checks).padStart(6)}  ${fmt(r.maxDiff).padStart(9)}  ${r.label.slice(0, wl).padEnd(wl)}  ${r.ok ? 'ok' : 'FAIL'}`,
  );
}

const failed = rows.filter((r) => !r.ok);
if (failed.length) {
  console.error(`\nparity: ${failed.length} of ${rows.length} pipelines failed`);
  for (const r of failed) console.error(`  ${r.game} / ${r.pipeline} / ${r.label}: diff ${fmt(r.maxDiff)}`);
  process.exit(1);
}
console.log(`\nparity: ${rows.length} pipelines match Python within tolerance`);
