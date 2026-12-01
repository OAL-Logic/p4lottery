/** Pure helpers shared by `probe-feeds.mjs`, `sync-draws.mjs` and the unit tests. */

const WAF_HINT = /(akamai|cloudflare|captcha|access denied|request blocked|incapsula|imperva)/i;

/** Classify a probe response into a `FeedProbeReportV1` feed entry. */
export function classifyProbe({ slug, url, status, body }) {
  const wafBlocked = status === 403 || status === 429 || (status >= 400 && WAF_HINT.test(body ?? ''));
  let parsed = false;
  try {
    const j = JSON.parse(body);
    parsed = Array.isArray(j) ? j.length > 0 : j && typeof j === 'object';
  } catch {
    parsed = false;
  }
  return { slug, url, status, ok: status >= 200 && status < 300 && parsed && !wafBlocked, wafBlocked };
}

const pad = (n) => String(n);

/** Map one SODA row to wire format `[contestId, date, [[main], [bonus]]]`; `id` is assigned by the caller. */
export function sodaRow(adapter, row) {
  const date = String(row.draw_date).slice(0, 10);
  const nums = String(row.winning_numbers).trim().split(/\s+/).map(Number);
  if (nums.some((n) => !Number.isInteger(n))) return null;
  if (adapter === 'soda-powerball') {
    if (nums.length !== 6) return null;
    return { date, pools: [nums.slice(0, 5).sort((a, b) => a - b), [nums[5]]] };
  }
  if (adapter === 'soda-megamillions') {
    const mb = Number(row.mega_ball);
    if (nums.length !== 5 || !Number.isInteger(mb)) return null;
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
  if (!lastDate) return true;
  const ageDays = (now - Date.parse(`${lastDate}T00:00:00Z`)) / 86400000;
  return ageDays > cadenceDays * 3;
}
export { pad };
