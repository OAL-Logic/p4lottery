#!/usr/bin/env node
/**
 * Compile 0-based `CoveringDesignV1` tables for `public/data/covering/`.
 *
 * Source policy (AD-4):
 *  1. MIT `WynandVStaden/covering-design-records` publishes record SIZES and construction recipes.
 *     Its block lists come from La Jolla components that the repository does not redistribute.
 *     When `COVERING_RECORDS_DIR` holds component files `derived/components/C_<v>_<k>_<t>_<m>_<b>.txt`
 *     (one block per line, 1-based), the script verifies and ingests them as `source: 'mit-records'`.
 *     The record size table (`data/*.tsv`) annotates every design with `recordSize` when known.
 *  2. For every other tuple the script builds a greedy cover with a redundancy-removal pass and
 *     verifies it exhaustively. These designs carry `source: 'generated-verified'`.
 *  Tuples that are absent stay absent. The UI disables them and the worker returns the recoverable
 *  `WHEEL_DESIGN_UNAVAILABLE` error. The script never substitutes an unverified random closure.
 */
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
/** `COVERING_OUT_DIR` redirects the output (used by the compiler tests). */
const OUT = process.env.COVERING_OUT_DIR || join(here, '..', 'public', 'data', 'covering');
const RECORDS = process.env.COVERING_RECORDS_DIR || '';

const pop = (x) => {
  x = x - ((x >>> 1) & 0x55555555);
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  x = (x + (x >>> 4)) & 0x0f0f0f0f;
  return Math.imul(x, 0x01010101) >>> 24;
};

function combos(v, k) {
  const out = [];
  if (k === 0) return [0];
  const idx = Array.from({ length: k }, (_, i) => i);
  for (;;) {
    let m = 0;
    for (const i of idx) m |= 1 << i;
    out.push(m);
    let i = k - 1;
    while (i >= 0 && idx[i] === v - k + i) i--;
    if (i < 0) return out;
    idx[i]++;
    for (let j = i + 1; j < k; j++) idx[j] = idx[j - 1] + 1;
  }
}

const maskToBlock = (m, v) => {
  const b = [];
  for (let i = 0; i < v; i++) if (m & (1 << i)) b.push(i);
  return b;
};

function greedyCover(v, k, t, m) {
  const subs = combos(v, m);
  const blocks = combos(v, k);
  const S = subs.length;
  const W = Math.ceil(S / 32);
  const cov = blocks.map((b) => {
    const bits = new Uint32Array(W);
    for (let s = 0; s < S; s++) if (pop(b & subs[s]) >= t) bits[s >>> 5] |= 1 << (s & 31);
    return bits;
  });
  const covered = new Uint32Array(W);
  const chosen = [];
  let left = S;
  while (left > 0) {
    let best = -1;
    let bestGain = 0;
    for (let b = 0; b < blocks.length; b++) {
      let g = 0;
      const c = cov[b];
      for (let w = 0; w < W; w++) g += pop(c[w] & ~covered[w]);
      if (g > bestGain) {
        bestGain = g;
        best = b;
      }
    }
    chosen.push(best);
    const c = cov[best];
    for (let w = 0; w < W; w++) covered[w] |= c[w];
    left -= bestGain;
  }
  // redundancy removal
  const count = new Uint16Array(S);
  for (const b of chosen) for (let s = 0; s < S; s++) if (cov[b][s >>> 5] & (1 << (s & 31))) count[s]++;
  const keep = new Set(chosen);
  for (const b of [...chosen].reverse()) {
    let removable = true;
    for (let s = 0; s < S && removable; s++) if (cov[b][s >>> 5] & (1 << (s & 31)) && count[s] < 2) removable = false;
    if (removable) {
      keep.delete(b);
      for (let s = 0; s < S; s++) if (cov[b][s >>> 5] & (1 << (s & 31))) count[s]--;
    }
  }
  return [...keep].map((b) => maskToBlock(blocks[b], v)).sort(cmpBlock);
}

const cmpBlock = (a, b) => {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return 0;
};

/** Independent exhaustive verification (no shared state with the greedy builder). */
function verify(v, k, t, m, blocks) {
  const masks = blocks.map((b) => b.reduce((a, i) => a | (1 << i), 0));
  if (blocks.some((b) => b.length !== k || new Set(b).size !== k || b.some((x) => x < 0 || x >= v))) return false;
  for (const M of combos(v, m)) {
    let ok = false;
    for (const B of masks)
      if (pop(B & M) >= t) {
        ok = true;
        break;
      }
    if (!ok) return false;
  }
  return true;
}

function loadRecordSizes() {
  const sizes = new Map();
  if (!RECORDS) return sizes;
  const read = (f) => (existsSync(join(RECORDS, f)) ? readFileSync(join(RECORDS, f), 'utf-8').split('\n').slice(1) : []);
  for (const l of read('data/search_lottery.tsv')) {
    const [v, k, t, m, , ours] = l.split('\t').map(Number);
    if (ours) sizes.set(`${v},${k},${t},${m}`, ours);
  }
  for (const l of read('data/search_plain.tsv')) {
    const [v, k, t, , ours] = l.split('\t').map(Number);
    if (ours) sizes.set(`${v},${k},${t},${t}`, ours);
  }
  for (const l of read('data/derived.tsv')) {
    const [, v, k, t, m, , ours] = l.split('\t');
    if (ours) sizes.set(`${v},${k},${t},${m}`, Number(ours));
  }
  return sizes;
}

/** Ingest user-supplied La Jolla component files, checked against `data/components.tsv` sha1 sums. */
function ingestComponents() {
  const res = [];
  if (!RECORDS) return res;
  const dir = join(RECORDS, 'derived', 'components');
  if (!existsSync(dir)) return res;
  const sha = new Map();
  const tsv = join(RECORDS, 'data', 'components.tsv');
  if (existsSync(tsv))
    for (const l of readFileSync(tsv, 'utf-8').split('\n').slice(1)) {
      const c = l.split('\t');
      if (c[0]) sha.set(c[0], c[7]);
    }
  for (const f of readdirSync(dir)) {
    const m = /^C_(\d+)_(\d+)_(\d+)_(\d+)_(\d+)\.txt$/.exec(f);
    if (!m) continue;
    const text = readFileSync(join(dir, f));
    if (sha.get(f) && createHash('sha1').update(text).digest('hex') !== sha.get(f)) {
      console.warn(`skip ${f}: sha1 mismatch`);
      continue;
    }
    const [v, k, t, mm] = m.slice(1, 5).map(Number);
    const blocks = text
      .toString('utf-8')
      .split('\n')
      .filter((l) => l.trim())
      .map((l) => l.trim().split(/\s+/).map((x) => Number(x) - 1).sort((a, b) => a - b))
      .sort(cmpBlock);
    if (v <= 31 && verify(v, k, t, mm, blocks)) res.push({ v, k, t, m: mm, blocks, source: 'mit-records' });
    else console.warn(`skip ${f}: verification failed or v > 31`);
  }
  return res;
}

const PRESETS = [
  // k, v range, [t, m] pairs
  { k: 4, vs: [5, 12], tm: [[2, 4], [3, 4]] },
  { k: 5, vs: [6, 14], tm: [[2, 5], [3, 5], [4, 5], [3, 3]] },
  { k: 6, vs: [7, 14], tm: [[3, 6], [4, 6], [5, 6], [3, 3]] },
  { k: 7, vs: [8, 13], tm: [[4, 7], [5, 7], [6, 7]] },
  { k: 15, vs: [16, 19], tm: [[11, 15], [12, 15], [13, 15], [14, 15]] },
];
const MAX_BLOCKS = 1500;

mkdirSync(OUT, { recursive: true });
const recordSizes = loadRecordSizes();
const designs = [];
const seen = new Set();
for (const d of ingestComponents()) {
  designs.push(d);
  seen.add(`${d.v},${d.k},${d.t},${d.m}`);
}
for (const p of PRESETS) {
  for (let v = p.vs[0]; v <= p.vs[1]; v++) {
    for (const [t, m] of p.tm) {
      const key = `${v},${p.k},${t},${m}`;
      if (seen.has(key) || m > v || p.k > v || t > p.k || t > m) continue;
      const blocks = greedyCover(v, p.k, t, m);
      if (blocks.length > MAX_BLOCKS) continue;
      if (!verify(v, p.k, t, m, blocks)) throw new Error(`verification failed for ${key}`);
      designs.push({ v, k: p.k, t, m, blocks, source: 'generated-verified' });
      seen.add(key);
    }
  }
}

const byK = new Map();
const index = [];
for (const d of designs.sort((a, b) => a.k - b.k || a.v - b.v || a.t - b.t || a.m - b.m)) {
  const rec = recordSizes.get(`${d.v},${d.k},${d.t},${d.m}`);
  const full = {
    schema: 'p4lottery.covering-design',
    version: 1,
    v: d.v,
    k: d.k,
    t: d.t,
    m: d.m,
    blocks: d.blocks,
    source: d.source,
    verified: true,
    ...(rec ? { recordSize: rec } : {}),
  };
  if (!byK.has(d.k)) byK.set(d.k, []);
  byK.get(d.k).push(full);
  index.push({ v: d.v, k: d.k, t: d.t, m: d.m, size: d.blocks.length, source: d.source, ...(rec ? { recordSize: rec } : {}) });
}
// `hashes[k]` versions each table URL (`k<k>.json?v=<hash>`), so the CacheFirst tier never serves a stale table.
const hashes = {};
for (const [k, list] of byK) {
  const text = JSON.stringify({ designs: list });
  writeFileSync(join(OUT, `k${k}.json`), text);
  hashes[String(k)] = createHash('sha256').update(text).digest('hex').slice(0, 16);
}
writeFileSync(join(OUT, 'index.json'), JSON.stringify({ version: 1, designs: index, hashes }));
writeFileSync(
  join(OUT, 'NOTICE.txt'),
  'Record sizes in recordSize come from WynandVStaden/covering-design-records (MIT License, Copyright (c) 2026 Wynand van Staden).\n' +
    'Blocks marked generated-verified were built by web/scripts/build-covering-designs.mjs and checked exhaustively.\n',
);
console.log(`wrote ${designs.length} designs in ${byK.size} files`);
