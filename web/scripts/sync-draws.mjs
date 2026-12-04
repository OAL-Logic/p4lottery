#!/usr/bin/env node
/**
 * Append newer draws from probe-verified feeds to the draw snapshots.
 * Usage: node --experimental-strip-types scripts/sync-draws.mjs <report.json> <data-dir>
 * The flag lets Node load the slug helpers from `src/contracts/index.ts` (default on from Node 22.18).
 * Only feeds with `lock: true` that passed the probe are used.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { toUrlSlug } from '../src/contracts/index.ts';
import { mergeDraws } from './feeds-lib.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cfg = JSON.parse(readFileSync(join(root, 'data-feeds.json'), 'utf-8'));
const report = JSON.parse(readFileSync(process.argv[2] ?? 'feed-probe-report.json', 'utf-8'));
const dataDir = process.argv[3] ?? join(root, 'public', 'data');
let total = 0;
for (const f of cfg.feeds) {
  const probe = report.feeds.find((x) => x.slug === f.slug);
  if (!f.lock || !probe?.ok) {
    console.log(`skip ${f.slug} (lock=${f.lock}, probe ok=${probe?.ok ?? false})`);
    continue;
  }
  const file = join(dataDir, 'draws', `${toUrlSlug(f.slug)}.json`);
  if (!existsSync(file)) continue;
  const snap = JSON.parse(readFileSync(file, 'utf-8'));
  const last = snap.draws.length ? snap.draws[snap.draws.length - 1][1] : '1990-01-01';
  const q = `?$limit=50000&$order=draw_date%20ASC&$where=${encodeURIComponent(`draw_date > '${last}T00:00:00.000'`)}`;
  let rows;
  try {
    const res = await fetch(f.url + q, {
      headers: { accept: 'application/json', 'user-agent': 'p4lottery-sync' },
      signal: AbortSignal.timeout(30000),
    });
    if (!res.ok) {
      console.log(`skip ${f.slug}: HTTP ${res.status}`);
      continue;
    }
    rows = await res.json();
  } catch (e) {
    console.log(`skip ${f.slug}: ${e instanceof Error ? e.message : String(e)}`);
    continue;
  }
  if (!Array.isArray(rows)) {
    console.log(`skip ${f.slug}: feed did not return a JSON array`);
    continue;
  }
  if (rows.length >= 50000) console.log(`warn ${f.slug}: row limit reached, next run will fetch the rest`);
  const { snapshot, added } = mergeDraws(snap, f.adapter, rows);
  if (added) writeFileSync(file, JSON.stringify({ ...snapshot, generatedAt: new Date().toISOString() }));
  console.log(`${f.slug}: +${added} draws (last #${snapshot.draws.at(-1)?.[0]})`);
  total += added;
}
console.log(`synced ${total} new draws`);
