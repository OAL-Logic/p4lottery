import type { Attributes, DrawOutcome, DrawRecord, DrawRulesV1 } from '../contracts';
import { maxAcrossEras, poolDrawCounts } from '../contracts';

export interface ImportResult {
  records: DrawRecord[];
  errors: string[];
  /** True when contest ids were generated because the file had none. */
  autoIds: boolean;
  /** Data rows (CSV lines after the header, JSON items) the parser examined. */
  rows: number;
}

const ID_KEYS = ['contestid', 'contest', 'concurso', 'draw_id', 'drawid', 'id'];
const DATE_KEYS = ['date', 'data', 'draw_date', 'drawdate'];

function parseDate(s: string, order: 'DMY' | 'MDY'): string | null {
  const t = s.trim();
  let m = /^(\d{4})-(\d{1,2})-(\d{1,2})/.exec(t);
  let y: number, mo: number, d: number;
  if (m) {
    y = +m[1]!;
    mo = +m[2]!;
    d = +m[3]!;
  } else if ((m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(t))) {
    const a = +m[1]!;
    const b = +m[2]!;
    y = +m[3]!;
    if (a > 12) [d, mo] = [a, b];
    else if (b > 12) [mo, d] = [a, b];
    else if (order === 'DMY') [d, mo] = [a, b];
    else [mo, d] = [a, b];
  } else return null;
  if (mo < 1 || mo > 12 || d < 1 || d > 31) return null;
  return `${String(y).padStart(4, '0')}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

const looksLikeDate = (s: string) => /^\d{4}-\d{1,2}-\d{1,2}/.test(s.trim()) || /^\d{1,2}[/.-]\d{1,2}[/.-]\d{4}$/.test(s.trim());

function inRange(rules: DrawRulesV1, p: number, v: number): boolean {
  const def = p === 0 ? rules.mainPool : rules.bonusPools[p - 1]!;
  return Number.isInteger(v) && v >= def.min && v <= maxAcrossEras(rules, p);
}

/** Build an outcome list from a flat number row: outcome-major, pool-major, then category codes. */
function fromFlat(rules: DrawRulesV1, nums: number[], label: string, errors: string[]): DrawOutcome[] | null {
  const counts = poolDrawCounts(rules);
  const perOutcome = counts.reduce((a, b) => a + b, 0);
  const nCat = rules.categoricalPools.length;
  const expected = perOutcome * rules.drawsPerEvent + nCat * rules.drawsPerEvent;
  const expectedNoCat = perOutcome * rules.drawsPerEvent;
  if (nums.length !== expected && nums.length !== expectedNoCat) {
    errors.push(`${label}: expected ${expectedNoCat}${nCat ? ` (+${nCat * rules.drawsPerEvent} category)` : ''} values, found ${nums.length}`);
    return null;
  }
  let w = 0;
  const outs: DrawOutcome[] = [];
  for (let o = 0; o < rules.drawsPerEvent; o++) {
    const pools: number[][] = [];
    for (let p = 0; p < counts.length; p++) {
      const arr: number[] = [];
      for (let j = 0; j < counts[p]!; j++) {
        const v = nums[w++]!;
        if (!inRange(rules, p, v)) {
          errors.push(`${label}: value ${v} outside pool ${p === 0 ? 'main' : rules.bonusPools[p - 1]!.id}`);
          return null;
        }
        arr.push(v);
      }
      if (new Set(arr).size !== arr.length) {
        errors.push(`${label}: duplicate numbers in one pool`);
        return null;
      }
      pools.push(arr.sort((a, b) => a - b));
    }
    outs.push({ pools });
  }
  if (nums.length === expected && nCat) {
    for (let o = 0; o < rules.drawsPerEvent; o++) {
      const attributes: Attributes = {};
      for (const cp of rules.categoricalPools) {
        const code = nums[w++]!;
        if (!cp.values.some((v) => v.code === code)) {
          errors.push(`${label}: category code ${code} unknown for ${cp.id}`);
          return null;
        }
        attributes[cp.id] = code;
      }
      outs[o]!.attributes = attributes;
    }
  }
  return outs;
}

export function parseCsv(text: string, rules: DrawRulesV1): ImportResult {
  return parseCsvImpl(text, rules);
}

function parseCsvImpl(text: string, rules: DrawRulesV1, maxRows?: number): ImportResult {
  const errors: string[] = [];
  const lines = text.replace(/^\uFEFF/, '').split(/\r?\n/).filter((l) => l.trim() !== '');
  if (!lines.length) return { records: [], errors: ['File is empty'], autoIds: false, rows: 0 };
  const delim = [';', '\t', ','].find((d) => lines[0]!.includes(d)) ?? ',';
  const split = (l: string) => l.split(delim).map((c) => c.trim().replace(/^"|"$/g, ''));
  const order: 'DMY' | 'MDY' = rules.jurisdiction === 'us' ? 'MDY' : 'DMY';
  const first = split(lines[0]!);
  const hasHeader = first.some((c) => c !== '' && Number.isNaN(Number(c)) && !looksLikeDate(c));
  let idCol = -1;
  let dateCol = -1;
  let start = 0;
  if (hasHeader) {
    start = 1;
    const low = first.map((c) => c.toLowerCase());
    idCol = low.findIndex((c) => ID_KEYS.includes(c));
    dateCol = low.findIndex((c) => DATE_KEYS.includes(c));
  } else if (looksLikeDate(first[0]!)) dateCol = 0;
  else if (first.length > 1 && looksLikeDate(first[1]!)) {
    idCol = 0;
    dateCol = 1;
  }
  const rows = lines.length - start;
  if (maxRows != null && rows > maxRows) return { records: [], errors: [], autoIds: false, rows };
  if (dateCol < 0) return { records: [], errors: ['No date column found (expected YYYY-MM-DD or DD/MM/YYYY)'], autoIds: false, rows };
  const autoIds = idCol < 0;
  const records: DrawRecord[] = [];
  for (let li = start; li < lines.length; li++) {
    const cells = split(lines[li]!);
    const label = `line ${li + 1}`;
    const date = parseDate(cells[dateCol] ?? '', order);
    if (!date) {
      errors.push(`${label}: invalid date`);
      continue;
    }
    const nums = cells.filter((_, ci) => ci !== idCol && ci !== dateCol && cells[ci] !== '').map(Number);
    if (nums.some((n) => Number.isNaN(n))) {
      errors.push(`${label}: non-numeric value`);
      continue;
    }
    const draws = fromFlat(rules, nums, label, errors);
    if (!draws) continue;
    const contestId = autoIds ? 0 : Number(cells[idCol]);
    if (!autoIds && !Number.isInteger(contestId)) {
      errors.push(`${label}: invalid contest id`);
      continue;
    }
    records.push({ contestId, date, draws });
  }
  if (autoIds) {
    records.sort((a, b) => a.date.localeCompare(b.date));
    records.forEach((r, i) => (r.contestId = i + 1));
  } else records.sort((a, b) => a.contestId - b.contestId);
  checkDuplicates(records, errors);
  return { records, errors, autoIds, rows: lines.length - start };
}

function checkDuplicates(records: DrawRecord[], errors: string[]): void {
  const seen = new Set<number>();
  for (const r of records) {
    if (seen.has(r.contestId)) errors.push(`duplicate contest id ${r.contestId}`);
    seen.add(r.contestId);
  }
}

export function parseJson(text: string, rules: DrawRulesV1): ImportResult {
  return parseJsonImpl(text, rules);
}

function parseJsonImpl(text: string, rules: DrawRulesV1, maxRows?: number): ImportResult {
  const errors: string[] = [];
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    return { records: [], errors: ['Invalid JSON'], autoIds: false, rows: 0 };
  }
  const arr = Array.isArray(data) ? data : Array.isArray((data as { draws?: unknown })?.draws) ? (data as { draws: unknown[] }).draws : null;
  if (!arr) return { records: [], errors: ['Expected an array of draws'], autoIds: false, rows: 0 };
  if (maxRows != null && arr.length > maxRows) return { records: [], errors: [], autoIds: false, rows: arr.length };
  const order: 'DMY' | 'MDY' = rules.jurisdiction === 'us' ? 'MDY' : 'DMY';
  const records: DrawRecord[] = [];
  arr.forEach((item, i) => {
    const label = `item ${i + 1}`;
    if (!item || typeof item !== 'object') {
      errors.push(`${label}: not an object`);
      return;
    }
    const o = item as Record<string, unknown>;
    const id = Number(o.contestId ?? o.contest ?? o.concurso ?? o.draw_id ?? o.drawId);
    const date = parseDate(String(o.date ?? o.draw_date ?? o.data ?? ''), order);
    if (!Number.isInteger(id)) {
      errors.push(`${label}: missing contest id`);
      return;
    }
    if (!date) {
      errors.push(`${label}: invalid date`);
      return;
    }
    const before = errors.length;
    let draws: DrawOutcome[] | null = null;
    if (Array.isArray(o.draws)) {
      draws = (o.draws as DrawOutcome[]).map((d) => ({ pools: d.pools.map((p) => [...p].sort((a, b) => a - b)), attributes: d.attributes }));
      if (draws.length !== rules.drawsPerEvent) {
        errors.push(`${label}: expected ${rules.drawsPerEvent} outcomes`);
        return;
      }
    } else if (Array.isArray(o.numbers)) {
      const nums = [...(o.numbers as number[]), ...((o.bonus as number[] | undefined) ?? [])];
      draws = fromFlat(rules, nums, label, errors);
    }
    if (!draws) {
      if (errors.length === before) errors.push(`${label}: no numbers`);
      return;
    }
    records.push({ contestId: id, date, draws: draws.map((d) => (d.attributes ? d : { pools: d.pools })) });
  });
  records.sort((a, b) => a.contestId - b.contestId);
  checkDuplicates(records, errors);
  return { records, errors, autoIds: false, rows: arr.length };
}

export function parseDrawFile(text: string, filename: string, rules: DrawRulesV1): ImportResult {
  const trimmed = text.trimStart();
  if (filename.toLowerCase().endsWith('.json') || trimmed.startsWith('[') || trimmed.startsWith('{')) return parseJsonImpl(text, rules);
  return parseCsvImpl(text, rules);
}

/** Internal bounded variant used by `P4Storage.importDrawFile` to reject >`maxRows` before per-row parsing. */
export function parseDrawFileBounded(text: string, filename: string, rules: DrawRulesV1, maxRows: number): ImportResult {
  const trimmed = text.trimStart();
  if (filename.toLowerCase().endsWith('.json') || trimmed.startsWith('[') || trimmed.startsWith('{')) return parseJsonImpl(text, rules, maxRows);
  return parseCsvImpl(text, rules, maxRows);
}

/** Compact JSON wire format of `public/data/draws/*.json`: `[contestId, date, outcomes[], attrs?[]]`. */
export type DrawWireV1 = [number, string, number[][][], Attributes[]?];

export function wireToRecords(wire: DrawWireV1[]): DrawRecord[] {
  return wire.map(([contestId, date, outs, attrs]) => ({
    contestId,
    date,
    draws: outs.map((pools, o) => (attrs?.[o] ? { pools, attributes: attrs[o] } : { pools })),
  }));
}
