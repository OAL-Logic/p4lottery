#!/usr/bin/env node
/**
 * Pre-lock live feed probe. Writes a `FeedProbeReportV1` JSON file (contracts §5.2).
 * Usage: node scripts/probe-feeds.mjs <report.json>
 * Each endpoint gets a verdict: LOCKED_AUTOMATED, MANUAL_IMPORT_ONLY (WAF block or probe-only feed)
 * or DEGRADED (timeout, HTTP error, bad payload, stale data). Feed failures never fail the run.
 */
import { appendFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildProbeReport, probeEndpoint } from './feeds-lib.mjs';

const MAX_BODY_CHARS = 200000;
const TIMEOUT_MS = 20000;

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cfg = JSON.parse(readFileSync(join(root, 'data-feeds.json'), 'utf-8'));
const out = process.argv[2] ?? 'feed-probe-report.json';

function probeUrl(f) {
  if (!f.adapter.startsWith('soda-')) return f.url;
  const sep = f.url.includes('?') ? '&' : '?';
  return `${f.url}${sep}$limit=1&$order=draw_date%20DESC`;
}

async function probe(f) {
  const t0 = performance.now();
  try {
    const res = await fetch(probeUrl(f), {
      signal: AbortSignal.timeout(TIMEOUT_MS),
      headers: {
        accept: f.adapter.startsWith('csv-') ? 'text/csv,text/plain;q=0.9,*/*;q=0.5' : 'application/json',
        'user-agent': 'p4lottery-feed-probe',
      },
    });
    const body = (await res.text()).slice(0, MAX_BODY_CHARS);
    return probeEndpoint({ feed: f, httpStatus: res.status, latencyMs: performance.now() - t0, body });
  } catch (e) {
    const name = e && typeof e === 'object' ? e.name : '';
    const errorKind = name === 'TimeoutError' || name === 'AbortError' ? 'timeout' : 'network';
    return probeEndpoint({ feed: f, httpStatus: null, latencyMs: null, errorKind });
  }
}

const endpoints = await Promise.all(cfg.feeds.map(probe));
const report = buildProbeReport({
  endpoints,
  runId: process.env.GITHUB_RUN_ID ? `${process.env.GITHUB_RUN_ID}-${process.env.GITHUB_RUN_ATTEMPT ?? '1'}` : `local-${Date.now()}`,
  runnerOs: process.env.RUNNER_OS ?? process.platform,
});
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify(report, null, 2) + '\n');

// console output grouped by jurisdiction
const byCc = new Map();
for (const e of endpoints) {
  const cc = e.gameSlug.split('/')[0];
  if (!byCc.has(cc)) byCc.set(cc, []);
  byCc.get(cc).push(e);
}
for (const [cc, list] of byCc) {
  console.log(`[${cc}]`);
  for (const e of list)
    console.log(
      `  ${e.verdict.padEnd(18)} ${e.gameSlug.padEnd(20)} http=${e.httpStatus ?? '-'} ${e.latencyMs ?? '-'}ms` +
        `${e.wafSignature ? ` sig=${e.wafSignature}` : ''} latest=${e.latestDrawDate ?? '-'} ${e.notes}`,
    );
}
const s = report.summary;
console.log(`probed ${s.totalProbed}: ${s.lockedAutomated} locked, ${s.manualImportOnly} manual import only, ${s.degraded} degraded`);

if (process.env.GITHUB_STEP_SUMMARY) {
  const rows = endpoints.map(
    (e) =>
      `| \`${e.gameSlug}\` | ${e.provider} | ${e.httpStatus ?? '-'} | ${e.latencyMs ?? '-'} | ${e.wafSignature ?? '-'} | ${e.latestDrawDate ?? '-'} | **${e.verdict}** | ${e.notes} |`,
  );
  const md = [
    '### Feed probe (FeedProbeReportV1)',
    '',
    `${s.totalProbed} endpoints: ${s.lockedAutomated} locked, ${s.manualImportOnly} manual import only, ${s.degraded} degraded.`,
    '',
    '| Game | Provider | HTTP | ms | WAF signature | Latest draw | Verdict | Notes |',
    '|---|---|---|---|---|---|---|---|',
    ...rows,
    '',
  ].join('\n');
  try {
    appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
  } catch {
    /* summary is optional */
  }
}
