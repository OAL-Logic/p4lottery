#!/usr/bin/env node
/**
 * Live feed-availability probe. Writes a `FeedProbeReportV1` JSON file.
 * Usage: node scripts/probe-feeds.mjs <report.json>
 * Feeds blocked by a WAF (HTTP 403/429 or WAF markers) are never locked into the data branch.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { classifyProbe } from './feeds-lib.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cfg = JSON.parse(readFileSync(join(root, 'data-feeds.json'), 'utf-8'));
const out = process.argv[2] ?? 'feed-probe-report.json';
const feeds = [];
for (const f of cfg.feeds) {
  const sep = f.url.includes('?') ? '&' : '?';
  const url = f.adapter.startsWith('soda') ? `${f.url}${sep}$limit=1&$order=draw_date%20DESC` : f.url;
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(20000), headers: { accept: 'application/json', 'user-agent': 'p4lottery-feed-probe' } });
    feeds.push({ ...classifyProbe({ slug: f.slug, url: f.url, status: res.status, body: (await res.text()).slice(0, 4000) }) });
  } catch (e) {
    feeds.push({ slug: f.slug, url: f.url, status: 0, ok: false, wafBlocked: false });
  }
}
const report = { schema: 'p4lottery.feed-probe', version: 1, probedAt: new Date().toISOString(), feeds };
writeFileSync(out, JSON.stringify(report, null, 2) + '\n');
for (const f of feeds) console.log(`${f.ok ? 'OK  ' : 'FAIL'} ${f.slug} (${f.status})${f.wafBlocked ? ' WAF' : ''}`);
