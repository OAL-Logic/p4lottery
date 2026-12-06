/**
 * PII allowlist for Vault JSON, URL packs and syndicate sheets.
 * Keys that name personal data reject the whole payload. Unknown keys are stripped.
 */
import type { VaultPresetKind } from '../contracts';

const PII_KEY = new RegExp(
  '^(full_?name|first_?name|last_?name|surname|e_?mail|phone|mobile|telephone|tel|birth_?(date|day)|date_?of_?birth|dob|cpf|ssn|' +
    'national_?id|tax_?id|passport|address|street|city|zip|postal_?code|latitude|longitude|lat|lon|lng|gps|bankroll|' +
    'account|account_?id|account_?number|iban|password|username|user_?name|user)$',
  'i',
);

const PII_VALUES: { reason: string; re: RegExp }[] = [
  { reason: 'email', re: /[^\s@]+@[^\s@]+\.[^\s@]+/ },
  { reason: 'cpf-ssn', re: /\b\d{3}[.-]?\d{3}[.-]?\d{3}[-.]?\d{2}\b|\b\d{3}-\d{2}-\d{4}\b/ },
  { reason: 'phone', re: /\+?\d[\d\s().-]{8,}\d/ },
  { reason: 'full-date', re: /\b(19|20)\d{2}-\d{2}-\d{2}\b/ },
];

export interface PiiFinding {
  path: string;
  reason: string;
}

/** Walk any JSON-like value and report PII-named keys and PII-looking string values. */
export function scanPii(value: unknown, path = '$'): PiiFinding[] {
  const seen = new Set<string>();
  return scanInner(value, path).filter((f) => (seen.has(f.path) ? false : (seen.add(f.path), true)));
}

/** Random preset ids (`crypto.randomUUID()`). A run of hex digits in one can look like a phone number or CPF/SSN. */
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function scanInner(value: unknown, path: string): PiiFinding[] {
  const out: PiiFinding[] = [];
  if (typeof value === 'string') {
    // a UUID in an `id` field is a random identifier: its digit runs are not personal data. Measured on
    // N = 2,000,000 `crypto.randomUUID()` values (Node), the patterns below flag 17.1% of them, so an export
    // with three presets would fail its own import about 43% of the time
    if (path.endsWith('.id') && UUID.test(value)) return out;
    for (const p of PII_VALUES) if (p.re.test(value)) out.push({ path, reason: p.reason });
  } else if (Array.isArray(value)) {
    value.forEach((v, i) => out.push(...scanInner(v, `${path}[${i}]`)));
  } else if (value && typeof value === 'object') {
    for (const [k, v] of Object.entries(value)) {
      if (PII_KEY.test(k)) out.push({ path: `${path}.${k}`, reason: 'pii-key' });
      out.push(...scanInner(v, `${path}.${k}`));
    }
  }
  return out;
}

export class SchemaError extends Error {
  constructor(
    message: string,
    readonly findings: PiiFinding[] = [],
  ) {
    super(message);
  }
}

const DATA_KEYS: Record<VaultPresetKind, string[]> = {
  ticket: ['tickets', 'note'],
  filter: ['filters', 'pickCount', 'fixed', 'excluded', 'bonusFixed', 'bonusExcluded', 'bonusPicks'],
  wheel: ['v', 'k', 't', 'm', 'pool', 'keyNumbers', 'tickets', 'budget', 'attach'],
  'paper-trade': ['tickets', 'startContestId', 'createdAt', 'note'],
  syndicate: ['members', 'ticketCost', 'tickets', 'note', 'sharesTotal'],
};

export const MEMBER_ALIAS_MAX = 16;

function cleanValue(v: unknown, depth: number): unknown {
  if (depth > 6) return undefined;
  if (typeof v === 'number') return Number.isFinite(v) ? v : undefined;
  if (typeof v === 'boolean') return v;
  if (typeof v === 'string') return v.slice(0, 80);
  if (Array.isArray(v)) return v.slice(0, 500).map((x) => cleanValue(x, depth + 1)).filter((x) => x !== undefined);
  if (v && typeof v === 'object') {
    const o: Record<string, unknown> = {};
    for (const [k, x] of Object.entries(v)) {
      const c = cleanValue(x, depth + 1);
      if (c !== undefined) o[k] = c;
    }
    return o;
  }
  return undefined;
}

/** Reject on PII, strip unknown keys. Returns the cleaned `data` and the stripped key list. */
export function sanitizePresetData(kind: VaultPresetKind, data: unknown): { data: Record<string, unknown>; stripped: string[] } {
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new SchemaError('Preset data must be an object');
  const findings = scanPii(data, '$.data');
  if (findings.length) throw new SchemaError('PII_FIELD_REJECTED', findings);
  const allowed = new Set(DATA_KEYS[kind]);
  const out: Record<string, unknown> = {};
  const stripped: string[] = [];
  for (const [k, v] of Object.entries(data)) {
    if (!allowed.has(k)) {
      stripped.push(k);
      continue;
    }
    const c = cleanValue(v, 0);
    if (c !== undefined) out[k] = c;
  }
  return { data: out, stripped };
}

/** Syndicate seat aliases: short, non-PII labels only. */
export function isSafeAlias(alias: string): boolean {
  return alias.length > 0 && alias.length <= MEMBER_ALIAS_MAX && scanPii(alias).length === 0 && !/\d{4,}/.test(alias);
}
