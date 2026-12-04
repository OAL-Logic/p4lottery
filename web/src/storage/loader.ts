import type { CoveringDesignV1, DrawRecord, DrawRulesV1, SnapshotFreshness, SnapshotIntegrity } from '../contracts';
import { toUrlSlug } from '../contracts';
import { wireToRecords, type DrawWireV1 } from './importers';

export const baseUrl = (): string => {
  const b = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/';
  return b.endsWith('/') ? b : `${b}/`;
};

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${baseUrl()}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${path}`);
  return (await res.json()) as T;
}

export const fetchRules = async (slug: string) => getJson<DrawRulesV1>(`data/rules/${toUrlSlug(slug)}.json`);

export interface DrawFeed {
  slug: string;
  source: 'official' | 'synthetic';
  generatedAt: string;
  /** Stamped by `scripts/sync-draws.mjs`; absent on snapshots exported before Story 6.3. */
  freshness?: SnapshotFreshness;
  integrity?: SnapshotIntegrity;
  draws: DrawWireV1[];
}

export async function fetchDraws(slug: string): Promise<{ records: DrawRecord[]; source: DrawFeed['source']; generatedAt: string }> {
  const f = await getJson<DrawFeed>(`data/draws/${toUrlSlug(slug)}.json`);
  return { records: wireToRecords(f.draws), source: f.source, generatedAt: f.generatedAt };
}

export interface CoveringIndexEntry {
  v: number;
  k: number;
  t: number;
  m: number;
  size: number;
  recordSize?: number;
}

export interface CoveringIndex {
  designs: CoveringIndexEntry[];
  /** Content hash per `k` (sha256 prefix of `k<k>.json`); versions the CacheFirst table URL. */
  hashes?: Record<string, string>;
}

export const fetchCoveringIndex = () => getJson<CoveringIndex>('data/covering/index.json');
/** With `hash`, the URL is `k<k>.json?v=<hash>` (CacheFirst tier); without it, the NetworkFirst tier serves it. */
export const fetchCoveringDesigns = (k: number, hash?: string) =>
  getJson<{ designs: CoveringDesignV1[] }>(`data/covering/k${k}.json${hash ? `?v=${encodeURIComponent(hash)}` : ''}`);
