#!/usr/bin/env node
/**
 * Copy data-branch draw snapshots over the bundled snapshots, monotonic per file.
 * Usage: node --experimental-strip-types scripts/ingest-draws.mjs <data-branch-draws-dir> <public-draws-dir>
 * The flag lets Node load the slug helpers from `src/contracts/index.ts` (default on from Node 22.18).
 *
 * - Each file keeps the snapshot with the higher last contest id (`pickBase(bundled, branch)`).
 *   On a tie the data-branch file wins, so its `freshness` / `integrity` stamps stay.
 * - Only `toUrlSlug()` file names of registered games are read.
 * - A missing directory or a corrupt data-branch file never fails the run: the bundled file stays.
 * Exit code: 2 on a usage error, 0 otherwise.
 */
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fromUrlSlug } from '../src/contracts/index.ts';
import { lastContestId, pickBase } from './feeds-lib.mjs';

const [branchDir, publicDir] = process.argv.slice(2);
if (!branchDir || !publicDir) {
  console.error('usage: node --experimental-strip-types scripts/ingest-draws.mjs <data-branch-draws-dir> <public-draws-dir>');
  process.exit(2);
}

/** Parsed snapshot with its exact text, or `null` when missing, unreadable or not a snapshot. */
function readSnap(file) {
  if (!existsSync(file)) return null;
  try {
    const text = readFileSync(file, 'utf-8');
    const snap = JSON.parse(text);
    return snap && Array.isArray(snap.draws) ? { text, snap } : null;
  } catch {
    return null;
  }
}

if (!existsSync(branchDir) || !statSync(branchDir).isDirectory()) {
  console.log(`ingest-draws: no data-branch directory at ${branchDir}. Using bundled snapshots.`);
  process.exit(0);
}
mkdirSync(publicDir, { recursive: true });

const ingested = [];
const kept = [];
const skipped = [];
for (const name of readdirSync(branchDir).filter((f) => f.endsWith('.json')).sort()) {
  if (!fromUrlSlug(name.slice(0, -'.json'.length))) {
    skipped.push(name);
    console.log(`skip ${name}: not a registered game file name`);
    continue;
  }
  const branch = readSnap(join(branchDir, name));
  if (!branch) {
    skipped.push(name);
    console.log(`skip ${name}: data-branch file is not a valid snapshot; bundled file kept`);
    continue;
  }
  const target = join(publicDir, name);
  const bundled = readSnap(target);
  if (pickBase(bundled?.snap ?? null, branch.snap) === branch.snap) {
    writeFileSync(target, branch.text);
    ingested.push(name);
    console.log(`ingest ${name}: last contest ${lastContestId(branch.snap)} (bundled ${bundled ? lastContestId(bundled.snap) : 'none'})`);
  } else {
    kept.push(name);
    console.log(`keep ${name}: bundled last contest ${lastContestId(bundled.snap)} > data branch ${lastContestId(branch.snap)}`);
  }
}
console.log(`ingest-draws: ingested ${ingested.length}, kept bundled ${kept.length}, skipped ${skipped.length}`);
