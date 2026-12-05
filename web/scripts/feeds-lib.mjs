/** Pure helpers shared by `probe-feeds.mjs`, `sync-draws.mjs` and the unit tests. */
import { createHash } from 'node:crypto';

/** WAF / bot-wall markers, most specific vendor first. `null` vendor means a generic block page. */
const WAF_MARKERS = [
  [/akamai|reference\s*#\d+\.[0-9a-f]+/i, 'akamai'],
  [/cloudflare|cf-ray|attention required/i, 'cloudflare'],
  [/incapsula|imperva/i, 'imperva'],
  [/captcha/i, 'captcha'],
  [/access denied|request blocked|request rejected/i, null],
];

const isStructured = (body) => /^\s*[[{]/.test(body ?? '');

/**
 * WAF signature of one probe response (contracts §5.2 `wafSignature`).
 * - `timeout` when the fetch aborted, `network` on other fetch errors;
 * - `<vendor>-<status>` when a 2xx/4xx body carries a WAF marker (`akamai-403`);
 * - `http-403` / `http-429` without a marker; else `null`.
 * A 2xx JSON body is never scanned for markers (data may mention a vendor name).
 */
export function wafSignature({ httpStatus, body, errorKind }) {
  if (errorKind === 'timeout') return 'timeout';
  if (errorKind) return 'network';
  if (httpStatus == null) return null;
  const is2xx = httpStatus >= 200 && httpStatus < 300;
  const is4xx = httpStatus >= 400 && httpStatus < 500;
  if (is4xx || (is2xx && !isStructured(body))) {
    for (const [re, vendor] of WAF_MARKERS) {
      if (re.test(body ?? '')) return vendor ? `${vendor}-${httpStatus}` : `http-${httpStatus}`;
    }
  }
  if (httpStatus === 403 || httpStatus === 429) return `http-${httpStatus}`;
  return null;
}

/** True when the signature denotes a WAF block (a timeout or a network error is transient, not a block). */
export const isWafBlock = (sig) => sig !== null && sig !== 'timeout' && sig !== 'network';

const MONTHS = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
/** ISO date, or `null` unless the parts round-trip through `Date.UTC` (rejects `2026-13-45`, `31/02/2026`). */
const iso = (y, m, d) => {
  const t = new Date(Date.UTC(y, m - 1, d));
  if (t.getUTCFullYear() !== y || t.getUTCMonth() !== m - 1 || t.getUTCDate() !== d) return null;
  return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
};

/** `DD/MM/YYYY`, `DD-Mon-YYYY` or `YYYY-MM-DD...` to ISO date, else `null`. */
export function toIsoDate(s) {
  const t = String(s ?? '').trim();
  let m = /^(\d{4})-(\d{2})-(\d{2})(?:$|[T\s])/.exec(t);
  if (m) return iso(+m[1], +m[2], +m[3]);
  m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(t);
  if (m) return iso(+m[3], +m[2], +m[1]);
  m = /^(\d{1,2})[-\s]([A-Za-z]{3})[A-Za-z]*[-\s](\d{4})$/.exec(t);
  if (m && MONTHS[m[2].toLowerCase()]) return iso(+m[3], MONTHS[m[2].toLowerCase()], +m[1]);
  return null;
}

const posInt = (v) => {
  if (typeof v !== 'number' && typeof v !== 'string') return null;
  if (typeof v === 'string' && !v.trim()) return null;
  const n = Number(v);
  return Number.isInteger(n) && n >= 1 ? n : null;
};

/**
 * Parse a probe body per feed adapter.
 * Returns `{ parseValid, latestContestId, latestDrawDate }` and never throws.
 */
export function parseProbeBody(adapter, body) {
  const none = { parseValid: false, latestContestId: null, latestDrawDate: null };
  if (typeof body !== 'string' || !body.trim()) return none;
  try {
    if (adapter.startsWith('soda-')) {
      const rows = JSON.parse(body);
      if (!Array.isArray(rows)) return none;
      const dates = rows.map((r) => (r ? sodaRow(adapter, r) : null)).filter(Boolean).map((r) => r.date);
      if (!dates.length) return none;
      return { parseValid: true, latestContestId: null, latestDrawDate: dates.sort().at(-1) };
    }
    if (adapter === 'caixa-latest') {
      const j = JSON.parse(body);
      const id = posInt(j?.numero);
      const date = toIsoDate(j?.dataApuracao);
      if (!id || !date) return none;
      return { parseValid: true, latestContestId: id, latestDrawDate: date };
    }
    if (adapter === 'csv-draw-history') {
      // the operator may redirect the CSV export to its XML twin: read `<draw-number>` / `<draw-date>` then
      if (/^\s*<\?xml|^\s*<draw-results/i.test(body)) {
        let best = null;
        for (const m of body.matchAll(/<draw-number>\s*(\d+)\s*<\/draw-number>\s*<draw-date>\s*([^<]+?)\s*<\/draw-date>/gi)) {
          const date = toIsoDate(m[2]);
          if (date && (!best || date > best.date)) best = { date, id: posInt(m[1]) };
        }
        return best ? { parseValid: true, latestContestId: best.id, latestDrawDate: best.date } : none;
      }
      const lines = body.replace(/^﻿/, '').split(/\r?\n/).filter((l) => l.trim());
      if (lines.length < 2) return none;
      const head = lines[0].split(',').map((c) => c.trim().replace(/^"|"$/g, '').toLowerCase());
      const di = head.indexOf('drawdate');
      const ni = head.indexOf('drawnumber');
      if (di < 0) return none;
      let best = null;
      for (const l of lines.slice(1)) {
        const cells = l.split(',').map((c) => c.trim().replace(/^"|"$/g, ''));
        const date = toIsoDate(cells[di]);
        if (date && (!best || date > best.date)) best = { date, id: ni >= 0 ? posInt(cells[ni]) : null };
      }
      if (!best) return none;
      return { parseValid: true, latestContestId: best.id, latestDrawDate: best.date };
    }
  } catch {
    return none;
  }
  return none;
}

/**
 * Per-endpoint verdict (contracts §5.2). Order matters:
 * WAF block (permanent for the runner IP) → MANUAL_IMPORT_ONLY; not 2xx or unparsable (transient) → DEGRADED;
 * probe-only feed → MANUAL_IMPORT_ONLY; stale beyond 3 × cadence → DEGRADED; else LOCKED_AUTOMATED.
 */
export function probeVerdict({ lock, httpStatus, wafBlocked, wafSignature: sig = null, parseValid, latestDrawDate, cadenceDays, now = Date.now() }) {
  if (wafBlocked) return { verdict: 'MANUAL_IMPORT_ONLY', notes: `waf-blocked (${sig ?? `http-${httpStatus}`})` };
  if (httpStatus == null) return { verdict: 'DEGRADED', notes: `no response (${sig ?? 'network'})` };
  if (!(httpStatus >= 200 && httpStatus < 300)) return { verdict: 'DEGRADED', notes: `http ${httpStatus}` };
  if (!parseValid) return { verdict: 'DEGRADED', notes: 'unparsable or empty payload' };
  if (!lock) return { verdict: 'MANUAL_IMPORT_ONLY', notes: 'probe only (lock: false)' };
  if (isStale(latestDrawDate, cadenceDays, now)) return { verdict: 'DEGRADED', notes: `stale: latest draw ${latestDrawDate ?? 'unknown'} older than ${cadenceDays * 3} days` };
  return { verdict: 'LOCKED_AUTOMATED', notes: 'healthy' };
}

/** Build one `FeedProbeEndpointResult` with exactly the contract keys. */
export function probeEndpoint({ feed, httpStatus = null, latencyMs = null, body = '', errorKind = null, now = Date.now() }) {
  const sig = wafSignature({ httpStatus, body, errorKind });
  const wafBlocked = isWafBlock(sig);
  const parsed = httpStatus != null && httpStatus >= 200 && httpStatus < 300 && !wafBlocked ? parseProbeBody(feed.adapter, body) : { parseValid: false, latestContestId: null, latestDrawDate: null };
  const { verdict, notes } = probeVerdict({
    lock: feed.lock === true,
    httpStatus,
    wafBlocked,
    wafSignature: sig,
    parseValid: parsed.parseValid,
    latestDrawDate: parsed.latestDrawDate,
    cadenceDays: feed.cadenceDays,
    now,
  });
  return {
    gameSlug: feed.slug,
    provider: feed.provider,
    url: feed.url,
    httpStatus,
    latencyMs: latencyMs == null ? null : Math.max(0, Math.round(latencyMs)),
    wafBlocked,
    wafSignature: sig,
    parseValid: parsed.parseValid,
    latestContestId: parsed.latestContestId,
    latestDrawDate: parsed.latestDrawDate,
    verdict,
    notes,
  };
}

/** Wrap endpoint results into a `FeedProbeReportV1`. */
export function buildProbeReport({ endpoints, runId, runnerOs, probedAt = new Date().toISOString() }) {
  const count = (v) => endpoints.filter((e) => e.verdict === v).length;
  return {
    schemaVersion: 'feed-probe-report.v1',
    runId: String(runId || 'local'),
    probedAt,
    runnerOs: String(runnerOs || 'unknown'),
    summary: {
      totalProbed: endpoints.length,
      lockedAutomated: count('LOCKED_AUTOMATED'),
      manualImportOnly: count('MANUAL_IMPORT_ONLY'),
      degraded: count('DEGRADED'),
    },
    endpoints,
  };
}

/** Map one SODA row to `{ date, pools }`; the contest id is assigned by the caller. */
export function sodaRow(adapter, row) {
  if (!row || row.draw_date == null || row.winning_numbers == null) return null;
  const date = toIsoDate(row.draw_date);
  if (!date) return null;
  const nums = String(row.winning_numbers).trim().split(/\s+/).map(Number);
  if (nums.some((n) => !Number.isInteger(n))) return null;
  if (adapter === 'soda-powerball') {
    if (nums.length !== 6) return null;
    return { date, pools: [nums.slice(0, 5).sort((a, b) => a - b), [nums[5]]] };
  }
  if (adapter === 'soda-megamillions') {
    if (row.mega_ball == null || String(row.mega_ball).trim() === '') return null;
    const mb = Number(row.mega_ball);
    if (nums.length !== 5 || !Number.isInteger(mb) || mb < 1) return null;
    return { date, pools: [nums.slice(0, 5).sort((a, b) => a - b), [mb]] };
  }
  return null;
}

/**
 * Append rows newer than the snapshot. Monotonic guard: ids only grow, dates only advance,
 * and anything not newer than the stored last draw is ignored.
 */
export function mergeDraws(snapshot, adapter, rows) {
  const draws = snapshot.draws.slice();
  const lastDate = draws.length ? draws[draws.length - 1][1] : '0000-00-00';
  let lastId = draws.length ? draws[draws.length - 1][0] : 0;
  const fresh = rows
    .map((r) => sodaRow(adapter, r))
    .filter((r) => r && r.date > lastDate)
    .sort((a, b) => a.date.localeCompare(b.date));
  let added = 0;
  let prev = lastDate;
  for (const r of fresh) {
    if (r.date <= prev) continue;
    lastId += 1;
    draws.push([lastId, r.date, [r.pools]]);
    prev = r.date;
    added++;
  }
  return { snapshot: { ...snapshot, draws }, added };
}

/** Cadence-derived stale alert. */
export function isStale(lastDate, cadenceDays, now = Date.now()) {
  const d = toIsoDate(lastDate);
  if (!d) return true;
  const t = Date.parse(`${d}T00:00:00Z`);
  if (Number.isNaN(t)) return true;
  return (now - t) / 86400000 > cadenceDays * 3;
}

/** Highest contest id of a wire snapshot (`0` when empty or missing); does not assume sorted draws. */
export const lastContestId = (snap) => (snap?.draws ?? []).reduce((m, d) => Math.max(m, Number(d[0]) || 0), 0);

/**
 * `freshness` + `integrity` metadata of a wire snapshot (contracts §5.1).
 * `sha256` hashes the canonical `JSON.stringify(draws)` of the compact wire draws.
 */
export function snapshotMeta(snapshot, cadenceDays, lastSyncedAt) {
  const draws = snapshot.draws ?? [];
  let monotonic = true;
  let min = Infinity;
  let max = -Infinity;
  let latest = null;
  const distinct = new Set();
  for (let i = 0; i < draws.length; i++) {
    const id = Number(draws[i][0]);
    if (!Number.isInteger(id) || id < 1) {
      monotonic = false;
      continue;
    }
    if (i > 0 && !(id > Number(draws[i - 1][0]))) monotonic = false;
    if (id < min) min = id;
    if (id > max) {
      max = id;
      latest = draws[i];
    }
    distinct.add(id);
  }
  const hasValid = distinct.size > 0;
  const minId = hasValid ? min : 0;
  const maxId = hasValid ? max : 0;
  return {
    freshness: {
      lastSyncedAt,
      latestContestId: latest ? Number(latest[0]) : 0,
      latestDrawDate: latest ? String(latest[1]) : null,
      totalDraws: draws.length,
      staleThresholdDays: Math.max(1, Math.ceil(cadenceDays * 3)),
    },
    integrity: {
      sha256: createHash('sha256').update(JSON.stringify(draws)).digest('hex'),
      monotonicVerified: monotonic,
      minContestId: minId,
      maxContestId: maxId,
      gapCount: hasValid ? maxId - minId + 1 - distinct.size : 0,
    },
  };
}

/** Monotonic CI base (contracts §5.1 rule 3): the snapshot with the higher last contest id; `previous` wins ties. */
export function pickBase(bundled, previous) {
  if (!previous?.draws) return bundled ?? null;
  if (!bundled?.draws) return previous;
  return lastContestId(previous) >= lastContestId(bundled) ? previous : bundled;
}

/** Fetch gate: only a locked SODA feed whose probe endpoint (by `gameSlug`) is `LOCKED_AUTOMATED`. */
export function shouldFetch(feed, endpoints) {
  const ep = (Array.isArray(endpoints) ? endpoints : []).find((x) => x && x.gameSlug === feed.slug);
  return feed.lock === true && ep?.verdict === 'LOCKED_AUTOMATED' && String(feed.adapter).startsWith('soda-');
}

/**
 * Snapshot to write: `added > 0` stamps `lastSyncedAt` / `generatedAt` with `now`; otherwise the base values
 * are kept, so unchanged data compares equal. `draws` stays the last key; `freshness` / `integrity` are recomputed.
 */
export function stampSnapshot(base, merged, added, cadenceDays, now) {
  const lastSyncedAt = added > 0 ? now : (base.freshness?.lastSyncedAt ?? base.generatedAt ?? now);
  const { freshness, integrity } = snapshotMeta(merged, cadenceDays, lastSyncedAt);
  const { draws, freshness: _f, integrity: _i, ...rest } = merged;
  return { ...rest, generatedAt: added > 0 ? now : (base.generatedAt ?? now), freshness, integrity, draws };
}
