import type { Ticket, UrlPackPayloadV1 } from '../contracts';
import { LAUNCH_SLUGS } from '../contracts';
import { SchemaError, scanPii } from './pii';

export const URL_PACK_MAX_BYTES = 4096;
const PREFIX = '#v1=';

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';

export function toBase64Url(bytes: Uint8Array): string {
  let out = '';
  for (let i = 0; i < bytes.length; i += 3) {
    const n = (bytes[i]! << 16) | ((bytes[i + 1] ?? 0) << 8) | (bytes[i + 2] ?? 0);
    out += B64[(n >> 18) & 63]! + B64[(n >> 12) & 63]!;
    if (i + 1 < bytes.length) out += B64[(n >> 6) & 63]!;
    if (i + 2 < bytes.length) out += B64[n & 63]!;
  }
  return out;
}

export function fromBase64Url(s: string): Uint8Array {
  const out: number[] = [];
  let acc = 0;
  let bits = 0;
  for (const ch of s) {
    const v = B64.indexOf(ch);
    if (v < 0) throw new SchemaError('Invalid base64url');
    acc = (acc << 6) | v;
    bits += 6;
    if (bits >= 8) {
      bits -= 8;
      out.push((acc >> bits) & 0xff);
    }
  }
  return Uint8Array.from(out);
}

export type EncodeResult = { ok: true; hash: string; bytes: number } | { ok: false; reason: 'TOO_LARGE' | 'PII'; bytes?: number };

function cleanTicket(t: unknown): Ticket | null {
  if (!t || typeof t !== 'object') return null;
  const pools = (t as Ticket).pools;
  if (!Array.isArray(pools) || pools.length > 4) return null;
  const clean: number[][] = [];
  for (const p of pools) {
    if (!Array.isArray(p) || p.length > 100 || p.some((x) => !Number.isInteger(x) || x < 0 || x > 999)) return null;
    clean.push(p.slice());
  }
  const res: Ticket = { pools: clean };
  const attrs = (t as Ticket).attributes;
  if (attrs && typeof attrs === 'object') {
    const a: Record<string, string | number> = {};
    for (const [k, v] of Object.entries(attrs)) if (typeof v === 'number' && /^[a-z-]{1,20}$/.test(k)) a[k] = v;
    if (Object.keys(a).length) res.attributes = a;
  }
  return res;
}

/** Allowlist-validate a payload. Throws `SchemaError` on PII or bad shape. */
export function validateUrlPack(raw: unknown): UrlPackPayloadV1 {
  if (!raw || typeof raw !== 'object') throw new SchemaError('Pack must be an object');
  const findings = scanPii(raw);
  if (findings.length) throw new SchemaError('PII_FIELD_REJECTED', findings);
  const o = raw as Record<string, unknown>;
  if (o.v !== 1) throw new SchemaError('Unsupported pack version');
  if (typeof o.slug !== 'string' || !(LAUNCH_SLUGS as readonly string[]).includes(o.slug)) throw new SchemaError('Unknown game slug');
  if (!Array.isArray(o.tickets) || o.tickets.length > 200) throw new SchemaError('Bad tickets');
  const tickets = o.tickets.map(cleanTicket);
  if (tickets.some((t) => t === null)) throw new SchemaError('Bad ticket');
  const out: UrlPackPayloadV1 = { v: 1, slug: o.slug, tickets: tickets as Ticket[] };
  if (typeof o.label === 'string' && o.label) out.label = o.label.slice(0, 24);
  return out;
}

export function encodeUrlPack(payload: UrlPackPayloadV1): EncodeResult {
  let clean: UrlPackPayloadV1;
  try {
    clean = validateUrlPack(payload);
  } catch {
    return { ok: false, reason: 'PII' };
  }
  const bytes = new TextEncoder().encode(JSON.stringify(clean));
  const b64 = toBase64Url(bytes);
  if (b64.length > URL_PACK_MAX_BYTES) return { ok: false, reason: 'TOO_LARGE', bytes: b64.length };
  return { ok: true, hash: PREFIX + b64, bytes: b64.length };
}

export function decodeUrlPack(hash: string): UrlPackPayloadV1 {
  if (!hash.startsWith(PREFIX)) throw new SchemaError('Not a v1 pack');
  const b64 = hash.slice(PREFIX.length);
  if (b64.length > URL_PACK_MAX_BYTES) throw new SchemaError('Pack exceeds 4 KB');
  const json = new TextDecoder().decode(fromBase64Url(b64));
  return validateUrlPack(JSON.parse(json));
}
