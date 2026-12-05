import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { describe, expect, it } from 'vitest';
import { LAUNCH_SLUGS, isGameSlug, toUrlSlug } from '../src/contracts';
import {
  buildProbeReport,
  isStale,
  mergeDraws,
  parseProbeBody,
  lastContestId,
  pickBase,
  probeEndpoint,
  probeVerdict,
  snapshotMeta,
  shouldFetch,
  sodaRow,
  stampSnapshot,
  toIsoDate,
  wafSignature,
  type FeedConfig,
  type WireSnapshot,
} from '../scripts/feeds-lib.mjs';
import { publicJson } from './helpers';

const webDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const feeds = JSON.parse(readFileSync(join(webDir, 'data-feeds.json'), 'utf-8')).feeds as FeedConfig[];

const NOW = Date.parse('2026-12-04T12:00:00Z');
const ENDPOINT_KEYS = [
  'gameSlug',
  'provider',
  'url',
  'httpStatus',
  'latencyMs',
  'wafBlocked',
  'wafSignature',
  'parseValid',
  'latestContestId',
  'latestDrawDate',
  'verdict',
  'notes',
].sort();
const REPORT_KEYS = ['schemaVersion', 'runId', 'probedAt', 'runnerOs', 'summary', 'endpoints'].sort();
const SUMMARY_KEYS = ['totalProbed', 'lockedAutomated', 'manualImportOnly', 'degraded'].sort();

const feed = (slug: string) => feeds.find((f) => f.slug === slug)!;
const sodaBody = (date: string) => JSON.stringify([{ draw_date: `${date}T00:00:00.000`, winning_numbers: '01 04 32 51 68 23' }]);

describe('data-feeds.json (AD-6)', () => {
  it('covers all 10 registered adapters once, with the required fields', () => {
    for (const f of feeds) {
      expect(isGameSlug(f.slug), f.slug).toBe(true);
      expect(f.provider, f.slug).toBeTruthy();
      expect(f.adapter, f.slug).toBeTruthy();
      expect(f.url, f.slug).toMatch(/^https:\/\//);
      expect(f.cadenceDays, f.slug).toBeGreaterThan(0);
      expect(typeof f.lock, f.slug).toBe('boolean');
    }
    expect(feeds.map((f) => f.slug).sort()).toEqual([...LAUNCH_SLUGS].sort());
  });
  it('locks only SODA feeds (Caixa / EU contest ids are not reconciled)', () => {
    for (const f of feeds) expect(f.lock, f.slug).toBe(f.adapter.startsWith('soda-'));
    expect(feeds.filter((f) => f.lock).map((f) => f.slug).sort()).toEqual(['us/mega-millions', 'us/powerball']);
  });
});

describe('wafSignature', () => {
  it.each([
    [{ httpStatus: 403, body: 'Access Denied. Reference #18.abc by Akamai' }, 'akamai-403'],
    [{ httpStatus: 403, body: '<html>Attention Required! | Cloudflare</html>' }, 'cloudflare-403'],
    [{ httpStatus: 200, body: '<html>please solve the captcha</html>' }, 'captcha-200'],
    [{ httpStatus: 403, body: '' }, 'http-403'],
    [{ httpStatus: 429, body: 'slow down' }, 'http-429'],
    [{ httpStatus: 401, body: 'Request blocked' }, 'http-401'],
    [{ httpStatus: null, errorKind: 'timeout' as const }, 'timeout'],
    [{ httpStatus: null, errorKind: 'network' as const }, 'network'],
    [{ httpStatus: 200, body: '[{"note":"cloudflare"}]' }, null],
    [{ httpStatus: 503, body: 'akamai' }, null],
    [{ httpStatus: 200, body: '[]' }, null],
  ])('%j -> %s', (x, sig) => {
    expect(wafSignature(x)).toBe(sig);
  });
});

describe('parseProbeBody', () => {
  it('SODA rows (Powerball, Mega Millions)', () => {
    expect(parseProbeBody('soda-powerball', sodaBody('2026-12-02'))).toEqual({ parseValid: true, latestContestId: null, latestDrawDate: '2026-12-02' });
    const mm = JSON.stringify([{ draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: '19' }]);
    expect(parseProbeBody('soda-megamillions', mm)).toMatchObject({ parseValid: true, latestDrawDate: '2026-11-27' });
    expect(parseProbeBody('soda-powerball', '[]').parseValid).toBe(false);
    expect(parseProbeBody('soda-powerball', '{"error":true}').parseValid).toBe(false);
    expect(parseProbeBody('soda-powerball', JSON.stringify([{ draw_date: 'not-a-date', winning_numbers: '01 04 32 51 68 23' }])).parseValid).toBe(false);
    expect(parseProbeBody('soda-megamillions', JSON.stringify([{ draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: '' }])).parseValid).toBe(false);
  });
  it('Caixa latest-result JSON', () => {
    const body = JSON.stringify({ numero: 3004, dataApuracao: '05/05/2026', listaDezenas: ['01', '02'] });
    expect(parseProbeBody('caixa-latest', body)).toEqual({ parseValid: true, latestContestId: 3004, latestDrawDate: '2026-05-05' });
    expect(parseProbeBody('caixa-latest', '{"numero":0}').parseValid).toBe(false);
    expect(parseProbeBody('caixa-latest', '{"numero":true,"dataApuracao":"05/05/2026"}').parseValid).toBe(false);
    expect(parseProbeBody('caixa-latest', '<html>').parseValid).toBe(false);
  });
  it('operator draw-history CSV (DD-Mon-YYYY)', () => {
    const csv = 'DrawDate,Ball 1,Ball 2,Ball 3,Ball 4,Ball 5,Lucky Star 1,Lucky Star 2,UK Millionaire Maker,DrawNumber\n02-Dec-2026,1,2,3,4,5,1,2,XYZ,1900\n28-Nov-2026,6,7,8,9,10,3,4,XYZ,1899\n';
    expect(parseProbeBody('csv-draw-history', csv)).toEqual({ parseValid: true, latestContestId: 1900, latestDrawDate: '2026-12-02' });
    expect(parseProbeBody('csv-draw-history', 'DrawDate\n').parseValid).toBe(false);
    const xml = '<?xml version="1.0"?><draw-results><game><draw><draw-number>1899</draw-number><draw-date>2026-11-28</draw-date></draw></game><game><draw><draw-number>1900</draw-number><draw-date>2026-12-02</draw-date></draw></game></draw-results>';
    expect(parseProbeBody('csv-draw-history', xml)).toEqual({ parseValid: true, latestContestId: 1900, latestDrawDate: '2026-12-02' });
    expect(parseProbeBody('unknown-adapter', '[1]').parseValid).toBe(false);
  });
  it('date helper', () => {
    expect(toIsoDate('05/05/2026')).toBe('2026-05-05');
    expect(toIsoDate('02-Dec-2026')).toBe('2026-12-02');
    expect(toIsoDate('2026-12-02T00:00:00.000')).toBe('2026-12-02');
    expect(toIsoDate('13/13/2026')).toBeNull();
    expect(toIsoDate('2026-13-45')).toBeNull();
    expect(toIsoDate('2026-12-01999')).toBeNull();
    expect(toIsoDate('2026-02-30')).toBeNull();
    expect(toIsoDate('31/02/2026')).toBeNull();
    expect(toIsoDate('30-Feb-2026')).toBeNull();
    expect(toIsoDate('29/02/2024')).toBe('2024-02-29');
  });
});

describe('probeVerdict matrix (contracts §5.2)', () => {
  const base = { lock: true, httpStatus: 200, wafBlocked: false, parseValid: true, latestDrawDate: '2026-12-03', cadenceDays: 3, now: NOW };
  it('locked healthy feed -> LOCKED_AUTOMATED', () => {
    expect(probeVerdict(base).verdict).toBe('LOCKED_AUTOMATED');
  });
  it('WAF block -> MANUAL_IMPORT_ONLY even for a locked feed', () => {
    expect(probeVerdict({ ...base, httpStatus: 403, wafBlocked: true, wafSignature: 'akamai-403', parseValid: false })).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', notes: expect.stringContaining('akamai-403') });
  });
  it('timeout / 5xx -> DEGRADED', () => {
    expect(probeVerdict({ ...base, httpStatus: null, wafSignature: 'timeout', parseValid: false }).verdict).toBe('DEGRADED');
    expect(probeVerdict({ ...base, httpStatus: 503, parseValid: false }).verdict).toBe('DEGRADED');
  });
  it('probe-only feed -> MANUAL_IMPORT_ONLY with a probe-only note; precedence keeps errors DEGRADED and stale MANUAL_IMPORT_ONLY', () => {
    expect(probeVerdict({ ...base, lock: false })).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', notes: expect.stringContaining('probe only') });
    expect(probeVerdict({ ...base, lock: false, httpStatus: 503, parseValid: false }).verdict).toBe('DEGRADED');
    expect(probeVerdict({ ...base, lock: false, parseValid: false, latestDrawDate: null }).verdict).toBe('DEGRADED');
    expect(probeVerdict({ ...base, lock: false, latestDrawDate: '2026-11-01' }).verdict).toBe('MANUAL_IMPORT_ONLY');
  });
  it('locked but stale -> DEGRADED', () => {
    expect(probeVerdict({ ...base, latestDrawDate: '2026-11-20' })).toMatchObject({ verdict: 'DEGRADED', notes: expect.stringContaining('stale') });
  });
  it('garbage latestDrawDate or NaN httpStatus never yields LOCKED_AUTOMATED', () => {
    expect(probeVerdict({ ...base, latestDrawDate: 'not-a-date' }).verdict).toBe('DEGRADED');
    expect(probeVerdict({ ...base, httpStatus: Number.NaN }).verdict).toBe('DEGRADED');
    expect(isStale('2026-13-45', 3, NOW)).toBe(true);
    expect(isStale('2026-02-30', 3, NOW)).toBe(true);
  });
  it('bad payload -> DEGRADED', () => {
    expect(probeVerdict({ ...base, parseValid: false, latestDrawDate: null }).verdict).toBe('DEGRADED');
  });
});

describe('probeEndpoint + buildProbeReport', () => {
  it('builds one contract-shaped endpoint per archetype feed', () => {
    const pb = probeEndpoint({ feed: feed('us/powerball'), httpStatus: 200, latencyMs: 123.4, body: sodaBody('2026-12-03'), now: NOW });
    expect(Object.keys(pb).sort()).toEqual(ENDPOINT_KEYS);
    expect(pb).toMatchObject({ verdict: 'LOCKED_AUTOMATED', parseValid: true, latestDrawDate: '2026-12-03', latencyMs: 123, wafBlocked: false, wafSignature: null });
    const ms = probeEndpoint({ feed: feed('br/mega-sena'), httpStatus: 403, latencyMs: 50, body: 'Access Denied - Akamai', now: NOW });
    expect(ms).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', wafBlocked: true, wafSignature: 'akamai-403', parseValid: false });
    const lf = probeEndpoint({ feed: feed('br/lotofacil'), httpStatus: 200, latencyMs: 80, body: JSON.stringify({ numero: 3680, dataApuracao: '03/12/2026' }), now: NOW });
    expect(lf).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', latestContestId: 3680, latestDrawDate: '2026-12-03', notes: expect.stringContaining('probe only') });
    const em = probeEndpoint({ feed: feed('eu/euro-millions'), errorKind: 'timeout', now: NOW });
    expect(em).toMatchObject({ verdict: 'DEGRADED', httpStatus: null, latencyMs: null, wafSignature: 'timeout', wafBlocked: false });

    const report = buildProbeReport({ endpoints: [pb, ms, lf, em], runId: 'r1', runnerOs: 'Linux', probedAt: '2026-12-04T12:00:00.000Z' });
    expect(Object.keys(report).sort()).toEqual(REPORT_KEYS);
    expect(Object.keys(report.summary).sort()).toEqual(SUMMARY_KEYS);
    expect(report.schemaVersion).toBe('feed-probe-report.v1');
    expect(report.summary).toEqual({ totalProbed: 4, lockedAutomated: 1, manualImportOnly: 2, degraded: 1 });
    for (const e of report.endpoints) expect(Object.keys(e).sort()).toEqual(ENDPOINT_KEYS);
  });
});

describe('snapshot metadata and monotonic base', () => {
  it.each(['us-powerball', 'br-mega-sena'])('%s: sha256, monotonic, min/max, gaps', (name) => {
    const snap = publicJson<WireSnapshot>(`draws/${name}.json`);
    const m = snapshotMeta(snap, 3, '2026-12-04T00:00:00.000Z');
    const last = snap.draws.at(-1)!;
    expect(m.integrity.sha256).toMatch(/^[a-f0-9]{64}$/);
    expect(m.integrity.sha256).toBe(createHash('sha256').update(JSON.stringify(snap.draws)).digest('hex'));
    expect(m.integrity.monotonicVerified).toBe(true);
    expect(m.integrity.maxContestId).toBe(last[0]);
    expect(m.integrity.minContestId).toBe(snap.draws[0]![0]);
    expect(m.integrity.gapCount).toBe(m.integrity.maxContestId - m.integrity.minContestId + 1 - snap.draws.length);
    expect(m.freshness).toEqual({ lastSyncedAt: '2026-12-04T00:00:00.000Z', latestContestId: last[0], latestDrawDate: last[1], totalDraws: snap.draws.length, staleThresholdDays: 9 });
  });
  it('detects gaps, unsorted latest draw, and invalid or non-monotonic ids', () => {
    const snap: WireSnapshot = { draws: [[1, '2020-01-01', [[[1]]]], [4, '2020-01-04', [[[2]]]], [3, '2020-01-08', [[[3]]]]] };
    const m = snapshotMeta(snap, 3, 'x');
    expect(m.integrity).toMatchObject({ monotonicVerified: false, minContestId: 1, maxContestId: 4, gapCount: 1 });
    expect(m.freshness).toMatchObject({ latestContestId: 4, latestDrawDate: '2020-01-04' });
    const bad = snapshotMeta({ draws: [[Number.NaN, '2020-01-01', [[[1]]]]] }, 3, 'x');
    expect(bad.integrity).toMatchObject({ monotonicVerified: false, minContestId: 0, maxContestId: 0, gapCount: 0 });
  });
  it('pickBase: a feed rollback never lowers the last contest id', () => {
    const mk = (n: number): WireSnapshot => ({ draws: Array.from({ length: n }, (_, i) => [i + 1, `2020-01-${String((i % 28) + 1).padStart(2, '0')}`, [[[1]]]] as WireSnapshot['draws'][number]) });
    const bundled = mk(2052);
    const previous = mk(2060);
    expect(pickBase(bundled, previous)).toBe(previous);
    expect(pickBase(previous, bundled)).toBe(previous);
    const tie = mk(2052);
    expect(pickBase(bundled, tie)).toBe(tie);
    expect(pickBase(bundled, null)).toBe(bundled);
    expect(pickBase(null, previous)).toBe(previous);
  });
  it('lastContestId is the max id, not the last element', () => {
    expect(lastContestId({ draws: [[5, '2020-01-02', [[[1]]]], [3, '2020-01-01', [[[1]]]]] })).toBe(5);
    expect(lastContestId({ draws: [] })).toBe(0);
    expect(lastContestId(null)).toBe(0);
  });
});

describe('sync fetch gate and stamp rule', () => {
  const ep = (gameSlug: string, verdict: 'LOCKED_AUTOMATED' | 'MANUAL_IMPORT_ONLY' | 'DEGRADED') => ({ gameSlug, verdict });
  it('fetches only locked SODA feeds with a LOCKED_AUTOMATED endpoint', () => {
    expect(shouldFetch(feed('us/powerball'), [ep('us/powerball', 'LOCKED_AUTOMATED')])).toBe(true);
    expect(shouldFetch(feed('br/mega-sena'), [ep('br/mega-sena', 'MANUAL_IMPORT_ONLY')])).toBe(false);
    expect(shouldFetch(feed('br/mega-sena'), [ep('br/mega-sena', 'LOCKED_AUTOMATED')])).toBe(false);
    expect(shouldFetch(feed('us/mega-millions'), [ep('us/mega-millions', 'DEGRADED')])).toBe(false);
    expect(shouldFetch(feed('us/powerball'), [ep('us/mega-millions', 'LOCKED_AUTOMATED')])).toBe(false);
    expect(shouldFetch(feed('us/powerball'), undefined)).toBe(false);
  });
  it('stamps run time only when draws were added', () => {
    const base = { slug: 'us/powerball', generatedAt: '2026-11-01T00:00:00Z', freshness: { lastSyncedAt: '2026-11-02T00:00:00Z' }, draws: [[1, '2020-01-01', [[[1, 2, 3, 4, 5], [1]]]]] } as WireSnapshot & { generatedAt: string };
    const merged = { ...base, draws: [...base.draws, [2, '2020-01-04', [[[2, 3, 4, 5, 6], [2]]]]] } as typeof base;
    const now = '2026-12-04T00:00:00.000Z';
    const up = stampSnapshot(base, merged, 1, 3, now);
    expect(up).toMatchObject({ generatedAt: now, freshness: { lastSyncedAt: now, latestContestId: 2, totalDraws: 2 }, integrity: { maxContestId: 2 } });
    expect(Object.keys(up).at(-1)).toBe('draws');
    const same = stampSnapshot(base, base, 0, 3, now);
    expect(same).toMatchObject({ generatedAt: '2026-11-01T00:00:00Z', freshness: { lastSyncedAt: '2026-11-02T00:00:00Z', latestContestId: 1 } });
    const { freshness: _f, ...noMeta } = base;
    expect(stampSnapshot(noMeta as typeof base, noMeta as typeof base, 0, 3, now).freshness.lastSyncedAt).toBe('2026-11-01T00:00:00Z');
  });
});

describe('probe-feeds script (contracts §5.2)', () => {
  it('writes FeedProbeReportV1, handles SODA/CSV headers, timeout/network errors and GITHUB_STEP_SUMMARY offline', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-probe-'));
    try {
      const today = new Date().toISOString().slice(0, 10);
      const reqLog = join(tmp, 'reqs.json');
      const stubPath = join(tmp, 'fetch-stub.mjs');
      writeFileSync(
        stubPath,
        `import { writeFileSync } from 'node:fs';
const reqs = [];
globalThis.fetch = async (url, init) => {
  const u = String(url);
  reqs.push({ url: u, accept: init?.headers?.accept ?? '' });
  writeFileSync(${JSON.stringify(reqLog)}, JSON.stringify(reqs));
  if (u.includes('d6yy-54nr')) return new Response(${JSON.stringify(JSON.stringify([{ draw_date: `${today}T00:00:00.000`, winning_numbers: '01 04 32 51 68 23' }]))}, { status: 200 });
  if (u.includes('5xaw-6ayf')) { const e = new Error('timed out'); e.name = 'TimeoutError'; throw e; }
  if (u.includes('national-lottery.co.uk')) return new Response('DrawDate,DrawNumber\\n02-Dec-2026,1900\\n', { status: 200 });
  if (u.includes('megasena')) return new Response('Access Denied Reference #18.abc Akamai', { status: 403 });
  throw new Error('offline');
};
`,
      );
      const outPath = join(tmp, 'nested', 'report.json');
      const summaryPath = join(tmp, 'summary.md');
      const r = spawnSync(process.execPath, ['--import', pathToFileURL(stubPath).href, 'scripts/probe-feeds.mjs', outPath], {
        cwd: webDir,
        encoding: 'utf-8',
        timeout: 30000,
        env: { ...process.env, GITHUB_STEP_SUMMARY: summaryPath, GITHUB_RUN_ID: '42', RUNNER_OS: 'Linux' },
      });
      expect(r.status, r.stderr).toBe(0);
      const report = JSON.parse(readFileSync(outPath, 'utf-8'));
      expect(Object.keys(report).sort()).toEqual(REPORT_KEYS);
      expect(report.schemaVersion).toBe('feed-probe-report.v1');
      expect(report.runId).toBe('42-1');
      expect(report.summary.totalProbed).toBe(10);
      expect(report.endpoints).toHaveLength(10);
      const bySlug = Object.fromEntries(report.endpoints.map((e: { gameSlug: string }) => [e.gameSlug, e]));
      expect(bySlug['us/powerball']).toMatchObject({ verdict: 'LOCKED_AUTOMATED', parseValid: true, latestDrawDate: today });
      expect(bySlug['us/mega-millions']).toMatchObject({ verdict: 'DEGRADED', httpStatus: null, wafSignature: 'timeout' });
      expect(bySlug['br/mega-sena']).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', wafBlocked: true, wafSignature: 'akamai-403' });
      expect(bySlug['eu/euro-millions']).toMatchObject({ verdict: 'MANUAL_IMPORT_ONLY', parseValid: true, latestContestId: 1900 });
      expect(bySlug['br/quina']).toMatchObject({ verdict: 'DEGRADED', httpStatus: null, wafSignature: 'network' });
      const reqs = JSON.parse(readFileSync(reqLog, 'utf-8')) as { url: string; accept: string }[];
      const pbReq = reqs.find((x) => x.url.includes('d6yy-54nr'))!;
      expect(pbReq.url).toContain('$limit=1&$order=draw_date%20DESC');
      expect(pbReq.accept).toBe('application/json');
      const emReq = reqs.find((x) => x.url.includes('national-lottery.co.uk'))!;
      expect(emReq.accept).toContain('text/csv');
      const md = readFileSync(summaryPath, 'utf-8');
      expect(md).toContain('### Feed probe (FeedProbeReportV1)');
      expect(md).toContain('`us/powerball`');
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });
});

describe('sync-draws script (AD-6)', () => {
  const run = (args: string[], extraNodeArgs: string[] = []) =>
    spawnSync(process.execPath, [...extraNodeArgs, '--experimental-strip-types', 'scripts/sync-draws.mjs', ...args], { cwd: webDir, encoding: 'utf-8', timeout: 30000 });
  const report = (verdict: string, overrides: Record<string, string> = {}) =>
    JSON.stringify(
      buildProbeReport({
        endpoints: feeds
          .map((f) => probeEndpoint({ feed: f, errorKind: 'network' }))
          .map((e) => ({ ...e, verdict: (overrides[e.gameSlug] ?? verdict) as 'DEGRADED' })),
        runId: 't',
        runnerOs: 'test',
      }),
    );

  it('requires <report.json> and <data-dir> (never defaults to public/data)', () => {
    const r = run([]);
    expect(r.status).toBe(2);
    expect(r.stderr).toContain('usage');
    expect(run(['report.json']).status).toBe(2);
  });

  it('loads the .ts contract under type stripping and runs offline on an empty data dir', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-sync-'));
    try {
      writeFileSync(join(tmp, 'report.json'), report('DEGRADED'));
      const r = run([join(tmp, 'report.json'), tmp]);
      expect(r.status, r.stderr).toBe(0);
      expect(r.stdout).toContain('synced 0 new draws');
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });

  it('keeps the newer previous data-branch snapshot and stamps freshness / integrity', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-sync-'));
    try {
      const data = join(tmp, 'data');
      const prev = join(tmp, 'prev');
      mkdirSync(join(data, 'draws'), { recursive: true });
      mkdirSync(join(prev, 'draws'), { recursive: true });
      const pb = publicJson<WireSnapshot & { generatedAt: string }>('draws/us-powerball.json');
      const ms = publicJson<WireSnapshot>('draws/br-mega-sena.json');
      const bundled = { ...pb, draws: pb.draws.slice(0, -8) };
      const previous = { ...pb, freshness: { lastSyncedAt: '2026-11-01T00:00:00.000Z' } };
      const pbName = `${toUrlSlug('us/powerball')}.json`;
      const msName = `${toUrlSlug('br/mega-sena')}.json`;
      writeFileSync(join(data, 'draws', pbName), JSON.stringify(bundled));
      writeFileSync(join(prev, 'draws', pbName), JSON.stringify(previous));
      writeFileSync(join(data, 'draws', msName), JSON.stringify(ms));
      // DEGRADED everywhere: nothing is fetched, so the run stays offline
      writeFileSync(join(tmp, 'report.json'), report('DEGRADED'));
      const r = run([join(tmp, 'report.json'), data, prev]);
      expect(r.status, r.stderr).toBe(0);
      expect(r.stdout).toContain('synced 0 new draws');
      expect(r.stdout).not.toContain('skip fetch');

      const outPb = JSON.parse(readFileSync(join(data, 'draws', pbName), 'utf-8'));
      expect(outPb.draws.at(-1)[0]).toBe(pb.draws.at(-1)![0]);
      expect(outPb.draws.length).toBe(pb.draws.length);
      expect(outPb.freshness).toMatchObject({ lastSyncedAt: '2026-11-01T00:00:00.000Z', latestContestId: pb.draws.at(-1)![0], staleThresholdDays: 9 });
      expect(outPb.integrity).toMatchObject({ monotonicVerified: true, maxContestId: pb.draws.at(-1)![0] });
      expect(outPb.integrity.sha256).toMatch(/^[a-f0-9]{64}$/);
      expect(Object.keys(outPb).at(-1)).toBe('draws');

      const outMs = JSON.parse(readFileSync(join(data, 'draws', msName), 'utf-8'));
      expect(outMs.draws).toEqual(ms.draws);
      expect(outMs.freshness.latestContestId).toBe(ms.draws.at(-1)![0]);
      expect(outMs.integrity.monotonicVerified).toBe(true);
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });

  it('fetches and appends newer rows for a LOCKED_AUTOMATED SODA feed and updates stamps', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-sync-'));
    try {
      const data = join(tmp, 'data');
      mkdirSync(join(data, 'draws'), { recursive: true });
      const pb = publicJson<WireSnapshot & { generatedAt: string }>('draws/us-powerball.json');
      const base = { ...pb, generatedAt: '2026-10-01T00:00:00.000Z', freshness: { lastSyncedAt: '2026-10-01T00:00:00.000Z' }, draws: pb.draws.slice(0, 10) };
      const pbName = `${toUrlSlug('us/powerball')}.json`;
      writeFileSync(join(data, 'draws', pbName), JSON.stringify(base));
      writeFileSync(join(tmp, 'report.json'), report('DEGRADED', { 'us/powerball': 'LOCKED_AUTOMATED' }));
      const stubPath = join(tmp, 'fetch-ok.mjs');
      writeFileSync(
        stubPath,
        `globalThis.fetch = async () => new Response(${JSON.stringify(
          JSON.stringify([
            { draw_date: '2099-01-01T00:00:00.000', winning_numbers: '01 02 03 04 05 06' },
            { draw_date: '2099-01-04T00:00:00.000', winning_numbers: '11 12 13 14 15 16' },
          ]),
        )}, { status: 200 });\n`,
      );
      const r = run([join(tmp, 'report.json'), data], ['--import', pathToFileURL(stubPath).href]);
      expect(r.status, r.stderr).toBe(0);
      expect(r.stdout).toContain('synced 2 new draws');
      const outPb = JSON.parse(readFileSync(join(data, 'draws', pbName), 'utf-8'));
      expect(outPb.draws.length).toBe(12);
      expect(outPb.draws.at(-1)[1]).toBe('2099-01-04');
      expect(outPb.generatedAt).not.toBe('2026-10-01T00:00:00.000Z');
      expect(outPb.freshness.lastSyncedAt).toBe(outPb.generatedAt);
      expect(outPb.integrity.sha256).toBe(createHash('sha256').update(JSON.stringify(outPb.draws)).digest('hex'));
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });

  it('preserves the newer previous snapshot when a LOCKED_AUTOMATED fetch fails with HTTP 503', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-sync-'));
    try {
      const data = join(tmp, 'data');
      const prev = join(tmp, 'prev');
      mkdirSync(join(data, 'draws'), { recursive: true });
      mkdirSync(join(prev, 'draws'), { recursive: true });
      const pb = publicJson<WireSnapshot & { generatedAt: string }>('draws/us-powerball.json');
      const bundled = { ...pb, draws: pb.draws.slice(0, -8) };
      const previous = { ...pb, freshness: { lastSyncedAt: '2026-11-01T00:00:00.000Z' } };
      const pbName = `${toUrlSlug('us/powerball')}.json`;
      writeFileSync(join(data, 'draws', pbName), JSON.stringify(bundled));
      writeFileSync(join(prev, 'draws', pbName), JSON.stringify(previous));
      writeFileSync(join(tmp, 'report.json'), report('DEGRADED', { 'us/powerball': 'LOCKED_AUTOMATED' }));
      const stubPath = join(tmp, 'fetch-503.mjs');
      writeFileSync(stubPath, `globalThis.fetch = async () => new Response('down', { status: 503 });\n`);
      const r = run([join(tmp, 'report.json'), data, prev], ['--import', pathToFileURL(stubPath).href]);
      expect(r.status, r.stderr).toBe(0);
      expect(r.stdout).toContain('skip fetch us/powerball: HTTP 503');
      const outPb = JSON.parse(readFileSync(join(data, 'draws', pbName), 'utf-8'));
      expect(outPb.draws.length).toBe(pb.draws.length);
      expect(outPb.freshness.latestContestId).toBe(pb.draws.at(-1)![0]);
      expect(outPb.integrity.monotonicVerified).toBe(true);
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });
});

describe('ingest-draws script (Story 6.4)', () => {
  const run = (args: string[]) =>
    spawnSync(process.execPath, ['--experimental-strip-types', 'scripts/ingest-draws.mjs', ...args], { cwd: webDir, encoding: 'utf-8', timeout: 30000 });
  const pbName = `${toUrlSlug('us/powerball')}.json`;
  const msName = `${toUrlSlug('br/mega-sena')}.json`;
  const lfName = `${toUrlSlug('br/lotofacil')}.json`;
  const pb = publicJson<WireSnapshot>('draws/us-powerball.json');
  const ms = publicJson<WireSnapshot>('draws/br-mega-sena.json');
  const lf = publicJson<WireSnapshot>('draws/br-lotofacil.json');
  const dirs = () => {
    const tmp = mkdtempSync(join(tmpdir(), 'p4-ingest-'));
    const branch = join(tmp, 'branch');
    const pub = join(tmp, 'public');
    mkdirSync(branch, { recursive: true });
    mkdirSync(pub, { recursive: true });
    return { tmp, branch, pub };
  };
  const read = (f: string) => JSON.parse(readFileSync(f, 'utf-8')) as WireSnapshot;

  it('requires <data-branch-draws-dir> and <public-draws-dir>', () => {
    expect(run([]).status).toBe(2);
    expect(run(['only-one']).status).toBe(2);
    expect(run([]).stderr).toContain('usage');
  });

  it('missing data-branch directory keeps the bundled files (exit 0)', () => {
    const { tmp, pub } = dirs();
    writeFileSync(join(pub, pbName), JSON.stringify(pb));
    const r = run([join(tmp, 'nope'), pub]);
    expect(r.status, r.stderr).toBe(0);
    expect(r.stdout).toContain('no data-branch directory');
    expect(read(join(pub, pbName)).draws).toEqual(pb.draws);
  });

  it('newer data-branch snapshot replaces the bundled one; older one is ignored', () => {
    const { branch, pub } = dirs();
    // Powerball: data branch newer (full) vs bundled older (trimmed)
    writeFileSync(join(pub, pbName), JSON.stringify({ ...pb, draws: pb.draws.slice(0, -8) }));
    const branchPb = JSON.stringify({ ...pb, freshness: { lastSyncedAt: '2026-11-01T00:00:00.000Z' } });
    writeFileSync(join(branch, pbName), branchPb);
    // Mega-Sena: data branch older (trimmed) vs bundled newer (full)
    writeFileSync(join(pub, msName), JSON.stringify(ms));
    writeFileSync(join(branch, msName), JSON.stringify({ ...ms, draws: ms.draws.slice(0, -3) }));
    const r = run([branch, pub]);
    expect(r.status, r.stderr).toBe(0);
    expect(readFileSync(join(pub, pbName), 'utf-8')).toBe(branchPb);
    expect(lastContestId(read(join(pub, msName)))).toBe(lastContestId(ms));
    expect(read(join(pub, msName)).draws).toEqual(ms.draws);
    expect(r.stdout).toContain(`keep ${msName}`);
    expect(r.stdout).toContain('ingested 1, kept bundled 1, skipped 0');
  });

  it('a tie keeps the data-branch file (its freshness stamps win)', () => {
    const { branch, pub } = dirs();
    writeFileSync(join(pub, msName), JSON.stringify(ms));
    writeFileSync(join(branch, msName), JSON.stringify({ ...ms, freshness: { lastSyncedAt: '2026-12-01T00:00:00.000Z' } }));
    expect(run([branch, pub]).status).toBe(0);
    expect((read(join(pub, msName)) as WireSnapshot & { freshness?: unknown }).freshness).toEqual({ lastSyncedAt: '2026-12-01T00:00:00.000Z' });
  });

  it('corrupt data-branch file keeps the bundled file and logs it', () => {
    const { branch, pub } = dirs();
    writeFileSync(join(pub, pbName), JSON.stringify(pb));
    writeFileSync(join(branch, pbName), '{"draws": [oops');
    writeFileSync(join(branch, msName), JSON.stringify({ no: 'draws' }));
    const r = run([branch, pub]);
    expect(r.status, r.stderr).toBe(0);
    expect(read(join(pub, pbName)).draws).toEqual(pb.draws);
    expect(r.stdout).toContain(`skip ${pbName}`);
    expect(r.stdout).toContain('skipped 2');
  });

  it('copies a data-branch file that is not bundled; ignores unregistered names', () => {
    const { branch, pub } = dirs();
    writeFileSync(join(branch, lfName), JSON.stringify(lf));
    writeFileSync(join(branch, 'xx-unknown.json'), JSON.stringify(lf));
    const r = run([branch, pub]);
    expect(r.status, r.stderr).toBe(0);
    expect(read(join(pub, lfName)).draws).toEqual(lf.draws);
    expect(r.stdout).toContain('skip xx-unknown.json');
    expect(readFileSync(join(pub, lfName), 'utf-8')).toBe(JSON.stringify(lf));
  });
});

describe('feed sync helpers (AD-6)', () => {
  it('maps Powerball and Mega Millions rows', () => {
    expect(sodaRow('soda-powerball', { draw_date: '2026-11-30T00:00:00.000', winning_numbers: '01 04 32 51 68 23' })).toEqual({ date: '2026-11-30', pools: [[1, 4, 32, 51, 68], [23]] });
    expect(sodaRow('soda-megamillions', { draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: '19' })).toEqual({ date: '2026-11-27', pools: [[8, 16, 18, 33, 48], [19]] });
    expect(sodaRow('soda-powerball', { draw_date: '2026-11-30', winning_numbers: 'bad' })).toBeNull();
    expect(sodaRow('soda-powerball', { draw_date: 'not-a-date', winning_numbers: '01 04 32 51 68 23' })).toBeNull();
    expect(sodaRow('soda-megamillions', { draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: null as unknown as string })).toBeNull();
    expect(sodaRow('soda-megamillions', { draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: ' ' })).toBeNull();
    expect(sodaRow('soda-megamillions', { draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: '0' })).toBeNull();
  });
  it('merge only appends strictly newer draws and never lowers contest ids', () => {
    const snap = { draws: [[1, '2020-01-01', [[[1, 2, 3, 4, 5], [1]]]], [2, '2020-01-04', [[[2, 3, 4, 5, 6], [2]]]]] as [number, string, number[][][]][] };
    const rows = [
      { draw_date: '2020-01-01T00:00:00.000', winning_numbers: '01 02 03 04 05 01' },
      { draw_date: '2020-01-04T00:00:00.000', winning_numbers: '02 03 04 05 06 02' },
      { draw_date: '2020-01-08T00:00:00.000', winning_numbers: '10 11 12 13 14 03' },
      { draw_date: '2020-01-11T00:00:00.000', winning_numbers: '20 21 22 23 24 04' },
    ];
    const r = mergeDraws(snap, 'soda-powerball', rows);
    expect(r.added).toBe(2);
    expect(r.snapshot.draws.map((d) => d[0])).toEqual([1, 2, 3, 4]);
    expect(mergeDraws(r.snapshot, 'soda-powerball', rows).added).toBe(0);
  });
  it('cadence-derived stale alert', () => {
    const now = Date.parse('2026-12-01T00:00:00Z');
    expect(isStale('2026-11-30', 3, now)).toBe(false);
    expect(isStale('2026-05-02', 3, now)).toBe(true);
  });
});
