import type { FeedProbeEndpointResult, FeedProbeReportV1, ProbeVerdict, SnapshotFreshness, SnapshotIntegrity } from '../src/contracts';

export type WireDraw = [number, string, number[][][], unknown[]?];
export interface WireSnapshot {
  draws: WireDraw[];
  [k: string]: unknown;
}
export interface FeedConfig {
  slug: string;
  provider: string;
  adapter: string;
  url: string;
  cadenceDays: number;
  lock: boolean;
  note?: string;
}

export function wafSignature(x: { httpStatus: number | null; body?: string; errorKind?: 'timeout' | 'network' | null }): string | null;
export function isWafBlock(sig: string | null): boolean;
export function toIsoDate(s: unknown): string | null;
export function parseProbeBody(
  adapter: string,
  body: string | undefined,
): { parseValid: boolean; latestContestId: number | null; latestDrawDate: string | null };
export function probeVerdict(x: {
  lock: boolean;
  httpStatus: number | null;
  wafBlocked: boolean;
  wafSignature?: string | null;
  parseValid: boolean;
  latestDrawDate: string | null;
  cadenceDays: number;
  now?: number;
}): { verdict: ProbeVerdict; notes: string };
export function probeEndpoint(x: {
  feed: FeedConfig;
  httpStatus?: number | null;
  latencyMs?: number | null;
  body?: string;
  errorKind?: 'timeout' | 'network' | null;
  now?: number;
}): FeedProbeEndpointResult;
export function buildProbeReport(x: {
  endpoints: FeedProbeEndpointResult[];
  runId?: string;
  runnerOs?: string;
  probedAt?: string;
}): FeedProbeReportV1;
export function sodaRow(adapter: string, row: Record<string, string>): { date: string; pools: number[][] } | null;
export function mergeDraws<S extends WireSnapshot>(snapshot: S, adapter: string, rows: Record<string, string>[]): { snapshot: S; added: number };
export function isStale(lastDate: string | null, cadenceDays: number, now?: number): boolean;
export function lastContestId(snap: WireSnapshot | null | undefined): number;
export function snapshotMeta(
  snapshot: WireSnapshot,
  cadenceDays: number,
  lastSyncedAt: string,
): { freshness: SnapshotFreshness; integrity: SnapshotIntegrity };
export function pickBase<S extends WireSnapshot>(bundled: S | null | undefined, previous: S | null | undefined): S | null;
export function shouldFetch(feed: Pick<FeedConfig, 'slug' | 'lock' | 'adapter'>, endpoints: Pick<FeedProbeEndpointResult, 'gameSlug' | 'verdict'>[] | undefined): boolean;
export function stampSnapshot<S extends WireSnapshot>(
  base: S,
  merged: S,
  added: number,
  cadenceDays: number,
  now: string,
): Omit<S, 'freshness' | 'integrity'> & { generatedAt: string; freshness: SnapshotFreshness; integrity: SnapshotIntegrity; draws: WireDraw[] };
