#!/usr/bin/env node
/**
 * Append newer draws from probe-verified feeds to the draw snapshots.
 * Usage: node --experimental-strip-types scripts/sync-draws.mjs <report.json> <data-dir> [<previous-dir>]
 * The flag lets Node load the slug helpers from `src/contracts/index.ts` (default on from Node 22.18).
 *
 * - Only feeds whose `FeedProbeReportV1` verdict is `LOCKED_AUTOMATED` are fetched (SODA adapters only).
 * - Monotonic base: each snapshot starts from the newer of the bundled snapshot (`<data-dir>`)
 *   and the previous data-branch snapshot (`<previous-dir>`), so a feed rollback never lowers the last contest id.
 * - Every snapshot written carries `freshness` and `integrity` metadata (contracts §5.1).
 * Network errors skip the feed; they never fail the run.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { toUrlSlug } from '../src/contracts/index.ts';
import { lastContestId, mergeDraws, pickBase, shouldFetch, stampSnapshot } from './feeds-lib.mjs';

if (!process.argv[2] || !process.argv[3]) {
  console.error('usage: node --experimental-strip-types scripts/sync-draws.mjs <report.json> <data-dir> [<previous-dir>]');
  process.exit(2);
}
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cfg = JSON.parse(readFileSync(join(root, 'data-feeds.json'), 'utf-8'));
const report = JSON.parse(readFileSync(process.argv[2], 'utf-8'));
const dataDir = process.argv[3];
const prevDir = process.argv[4] ?? null;
const endpoints = Array.isArray(report.endpoints) ? report.endpoints : [];

function readSnap(file) {
  if (!file || !existsSync(file)) return null;
  try {
    const s = JSON.parse(readFileSync(file, 'utf-8'));
    return s && Array.isArray(s.draws) ? s : null;
  } catch {
    return null;
  }
}

async function fetchRows(f, snap) {
  const last = snap.draws.length ? snap.draws[snap.draws.length - 1][1] : '1990-01-01';
  const sep = f.url.includes('?') ? '&' : '?';
  const q = `${sep}$limit=50000&$order=draw_date%20ASC&$where=${encodeURIComponent(`draw_date > '${last}T00:00:00.000'`)}`;
  try {
    const res = await fetch(f.url + q, {
      headers: { accept: 'application/json', 'user-agent': 'p4lottery-sync' },
      signal: AbortSignal.timeout(30000),
    });
    if (!res.ok) {
      console.log(`skip fetch ${f.slug}: HTTP ${res.status}`);
      return null;
    }
    const rows = await res.json();
    if (!Array.isArray(rows)) {
      console.log(`skip fetch ${f.slug}: feed did not return a JSON array`);
      return null;
    }
    if (rows.length >= 50000) console.log(`warn ${f.slug}: row limit reached, next run will fetch the rest`);
    return rows;
  } catch (e) {
    console.log(`skip fetch ${f.slug}: ${e instanceof Error ? e.message : String(e)}`);
    return null;
  }
}

let total = 0;
const now = new Date().toISOString();
for (const f of cfg.feeds) {
  const name = `${toUrlSlug(f.slug)}.json`;
  const file = join(dataDir, 'draws', name);
  const bundled = readSnap(file);
  const previous = prevDir ? readSnap(join(prevDir, 'draws', name)) : null;
  const base = pickBase(bundled, previous);
  if (!base) {
    console.log(`skip ${f.slug}: no snapshot`);
    continue;
  }
  if (previous && base === previous && lastContestId(previous) > lastContestId(bundled))
    console.log(`${f.slug}: base = previous data branch (#${lastContestId(previous)} > bundled #${lastContestId(bundled)})`);

  let snapshot = base;
  let added = 0;
  if (shouldFetch(f, endpoints)) {
    const rows = await fetchRows(f, base);
    if (rows) ({ snapshot, added } = mergeDraws(base, f.adapter, rows));
  } else {
    const ep = endpoints.find((x) => x.gameSlug === f.slug);
    console.log(`no fetch ${f.slug} (lock=${f.lock}, verdict=${ep?.verdict ?? 'none'})`);
  }

  const outSnap = stampSnapshot(base, snapshot, added, f.cadenceDays, now);
  const { freshness, integrity } = outSnap;
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, JSON.stringify(outSnap));
  console.log(`${f.slug}: +${added} draws (last #${freshness.latestContestId}, monotonic=${integrity.monotonicVerified})`);
  total += added;
}
console.log(`synced ${total} new draws`);
