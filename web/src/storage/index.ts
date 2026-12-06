/**
 * Sole persistence facade. UI code never touches IndexedDB, localStorage or fetch for draw data directly.
 */
import type {
  AnalysisResultLike,
  DrawRecord,
  DrawRulesV1,
  VaultExportV1,
  VaultPreset,
  VaultSettings,
} from './types';
import {
  computeRevision,
  packDraws,
  unpackDraws,
  type CompactDraws,
} from '../contracts';
import { memoryBackend, openBackend, type Backend, type Row } from './backends';
import { SchemaError, sanitizePresetData, scanPii } from './pii';
import { parseDrawFileBounded } from './importers';
import { fetchDraws } from './loader';

export { SchemaError } from './pii';
export * from './urlpack';
export * from './syndicate';
export { parseCsv, parseJson, parseDrawFile, wireToRecords, type ImportResult, type DrawWireV1 } from './importers';
export { memoryBackend, openBackend } from './backends';
export type { Backend } from './backends';

export interface StoredGame {
  slug: string;
  datasetRevision: string;
  lastContestId: number;
  lastDate: string | null;
  source: 'official' | 'import' | 'synthetic';
  draws: CompactDraws;
  updatedAt: number;
}

export type AcceptResult =
  | { accepted: true; game: StoredGame }
  | { accepted: false; reason: 'STALE_CONTEST' | 'EMPTY'; storedLast: number; incomingLast: number };

/** Largest draw-history file the import accepts (5 MiB). */
export const MAX_IMPORT_BYTES = 5 * 1024 * 1024;
/** Most data rows (CSV lines after the header, JSON items) the import accepts. */
export const MAX_IMPORT_ROWS = 50_000;

export type ImportErrorCode = 'TOO_LARGE' | 'TOO_MANY_ROWS' | 'NO_DRAWS' | 'STALE_CONTEST' | 'NOT_READY';

/** Result of `P4Storage.importDrawFile`. `errors` holds per-row English detail strings from the parser. */
export type ImportOutcome =
  | { ok: true; n: number; rejected: number; lastId: number; errors: string[] }
  | { ok: false; code: ImportErrorCode; errors: string[]; bytes?: number; rows?: number };

export interface LoadGameResult {
  game: StoredGame | null;
  /** Set when the bundled feed was older than the stored data (monotonic guard). */
  rejected?: { incoming: number; stored: number };
}

const THEME_KEY = 'p4_theme';

function safeLocal(fn: (ls: globalThis.Storage) => void): void {
  try {
    if (typeof localStorage !== 'undefined') fn(localStorage);
  } catch {
    /* storage unavailable: render without it */
  }
}

export class P4Storage {
  persisted = false;
  private channel: BroadcastChannel | null = null;
  private listeners = new Set<(msg: { type: string }) => void>();

  constructor(readonly backend: Backend) {
    try {
      if (typeof BroadcastChannel !== 'undefined') {
        this.channel = new BroadcastChannel('p4lottery-sync');
        this.channel.onmessage = (e) => this.listeners.forEach((l) => l(e.data));
      }
    } catch {
      this.channel = null;
    }
  }

  static async open(dbName?: string): Promise<P4Storage> {
    const s = new P4Storage(await openBackend(dbName));
    try {
      s.persisted = (await navigator.storage?.persist?.()) ?? false;
    } catch {
      s.persisted = false;
    }
    return s;
  }

  static memory(): P4Storage {
    return new P4Storage(memoryBackend());
  }

  onSync(cb: (msg: { type: string }) => void): () => void {
    this.listeners.add(cb);
    return () => this.listeners.delete(cb);
  }

  private notify(type: string) {
    try {
      this.channel?.postMessage({ type });
    } catch {
      /* no-op fallback */
    }
  }

  close(): void {
    this.channel?.close();
  }

  // ---- games -------------------------------------------------------------

  async getGame(slug: string): Promise<StoredGame | undefined> {
    const row = await this.backend.table('games').get(slug);
    return row as unknown as StoredGame | undefined;
  }

  /**
   * Monotonic `contestId` guard: a payload whose last contest id is below the stored one is rejected,
   * unless `override` is set (explicit CSV/JSON import).
   */
  async acceptSnapshot(
    rules: DrawRulesV1,
    records: DrawRecord[],
    source: StoredGame['source'],
    opts: { override?: boolean } = {},
  ): Promise<AcceptResult> {
    const stored = await this.getGame(rules.slug);
    const incomingLast = records.length ? Math.max(...records.map((r) => r.contestId)) : 0;
    if (!records.length) return { accepted: false, reason: 'EMPTY', storedLast: stored?.lastContestId ?? 0, incomingLast };
    // an explicit user import is never replaced by a bundled/official feed with the same last contest id
    if (stored && !opts.override && (incomingLast < stored.lastContestId || (source !== 'import' && stored.source === 'import' && incomingLast === stored.lastContestId)))
      return { accepted: false, reason: 'STALE_CONTEST', storedLast: stored.lastContestId, incomingLast };
    const draws = packDraws(rules, [...records].sort((a, b) => a.contestId - b.contestId));
    const revision = computeRevision(draws);
    const lastIdx = draws.n - 1;
    const game: StoredGame = {
      slug: rules.slug,
      datasetRevision: revision,
      lastContestId: draws.contestIds[lastIdx]!,
      lastDate: new Date(draws.days[lastIdx]! * 86400000).toISOString().slice(0, 10),
      source,
      draws,
      updatedAt: Date.now(),
    };
    await this.backend.table('games').put({ k: rules.slug, ...game } as Row);
    // revision bump invalidates derived analyses of this game
    if (stored && stored.datasetRevision !== revision) await this.invalidateAnalyses(rules.slug);
    this.notify('games');
    return { accepted: true, game };
  }

  /**
   * Sole draw loader: returns the stored game after offering it the bundled static snapshot.
   * The monotonic guard keeps newer stored data; fetch errors fall back to stored data.
   */
  async loadGame(rules: DrawRulesV1): Promise<LoadGameResult> {
    let game = (await this.getGame(rules.slug)) ?? null;
    let rejected: LoadGameResult['rejected'];
    try {
      const feed = await fetchDraws(rules.slug);
      if (feed.records.length) {
        const r = await this.acceptSnapshot(rules, feed.records, feed.source);
        if (r.accepted) game = r.game;
        else if (r.reason === 'STALE_CONTEST') rejected = { incoming: r.incomingLast, stored: r.storedLast };
      }
    } catch {
      /* offline or feed blocked: continue with stored data */
    }
    return rejected ? { game, rejected } : { game };
  }

  /**
   * Explicit user CSV/JSON import (the only override of the monotonic guard).
   * Bounds: `MAX_IMPORT_BYTES` and `MAX_IMPORT_ROWS`. Valid rows are stored; invalid rows are counted and listed.
   */
  async importDrawFile(rules: DrawRulesV1, text: string, filename: string, byteSize?: number): Promise<ImportOutcome> {
    const bytes = byteSize ?? new TextEncoder().encode(text).length;
    if (bytes > MAX_IMPORT_BYTES) return { ok: false, code: 'TOO_LARGE', errors: [], bytes };
    const parsed = parseDrawFileBounded(text, filename, rules, MAX_IMPORT_ROWS);
    if (parsed.rows > MAX_IMPORT_ROWS) return { ok: false, code: 'TOO_MANY_ROWS', errors: [], rows: parsed.rows };
    if (!parsed.records.length)
      return { ok: false, code: 'NO_DRAWS', errors: parsed.errors.length ? parsed.errors : ['No draws found'], rows: parsed.rows };
    const r = await this.acceptSnapshot(rules, parsed.records, 'import', { override: true });
    if (!r.accepted) return { ok: false, code: r.reason === 'EMPTY' ? 'NO_DRAWS' : 'STALE_CONTEST', errors: parsed.errors };
    return {
      ok: true,
      n: parsed.records.length,
      rejected: Math.max(0, parsed.rows - parsed.records.length),
      lastId: r.game.lastContestId,
      errors: parsed.errors,
    };
  }

  unpack(rules: DrawRulesV1, g: StoredGame): DrawRecord[] {
    return unpackDraws(rules, g.draws);
  }

  // ---- analyses ----------------------------------------------------------

  private analysisKey(slug: string, revision: string, variant: string) {
    return `${slug}|${revision}|${variant}`;
  }

  async getAnalysis<T = AnalysisResultLike>(slug: string, revision: string, variant = 'default'): Promise<T | undefined> {
    const row = await this.backend.table('analyses').get(this.analysisKey(slug, revision, variant));
    return row?.value as T | undefined;
  }

  async putAnalysis(slug: string, revision: string, value: unknown, variant = 'default'): Promise<void> {
    const rows = await this.backend.table('analyses').all();
    for (const r of rows) if (r.gameSlug === slug && r.revision !== revision) await this.backend.table('analyses').delete(r.k);
    await this.backend.table('analyses').put({ k: this.analysisKey(slug, revision, variant), gameSlug: slug, revision, value });
  }

  async invalidateAnalyses(slug: string): Promise<void> {
    const rows = await this.backend.table('analyses').all();
    for (const r of rows) if (r.gameSlug === slug) await this.backend.table('analyses').delete(r.k);
  }

  // ---- presets -----------------------------------------------------------

  async listPresets(gameSlug?: string): Promise<VaultPreset[]> {
    const rows = await this.backend.table('presets').all();
    return rows
      .map((r) => r.preset as VaultPreset)
      .filter((p) => p && (!gameSlug || p.gameSlug === gameSlug))
      .sort((a, b) => b.updatedAt - a.updatedAt);
  }

  async putPreset(p: Omit<VaultPreset, 'updatedAt'> & { updatedAt?: number }): Promise<VaultPreset> {
    const { data } = sanitizePresetData(p.kind, p.data);
    const clean: VaultPreset = { ...p, data, name: p.name.slice(0, 40), updatedAt: p.updatedAt ?? Date.now() };
    const f = scanPii(clean.name, '$.name');
    if (f.length) throw new SchemaError('PII_FIELD_REJECTED', f);
    await this.backend.table('presets').put({ k: clean.id, gameSlug: clean.gameSlug, kind: clean.kind, preset: clean });
    this.notify('presets');
    return clean;
  }

  async deletePreset(id: string): Promise<void> {
    await this.backend.table('presets').delete(id);
    this.notify('presets');
  }

  // ---- settings and theme mirror -----------------------------------------

  async getSettings(): Promise<VaultSettings> {
    const row = await this.backend.table('settings').get('user');
    return (row?.value as VaultSettings | undefined) ?? {};
  }

  async setSettings(patch: VaultSettings): Promise<VaultSettings> {
    const next = { ...(await this.getSettings()), ...patch };
    await this.backend.table('settings').put({ k: 'user', value: next, updatedAt: Date.now() });
    if (next.theme) safeLocal((ls) => ls.setItem(THEME_KEY, next.theme!));
    this.notify('settings');
    return next;
  }

  async getMeta<T>(key: string): Promise<T | undefined> {
    return (await this.backend.table('metadata').get(key))?.value as T | undefined;
  }

  async setMeta(key: string, value: unknown): Promise<void> {
    await this.backend.table('metadata').put({ k: key, value });
  }

  async getCache<T>(key: string): Promise<T | undefined> {
    return (await this.backend.table('cache').get(key))?.value as T | undefined;
  }

  async setCache(key: string, value: unknown): Promise<void> {
    await this.backend.table('cache').put({ k: key, value });
  }

  // ---- vault -------------------------------------------------------------

  async exportVault(): Promise<VaultExportV1> {
    return {
      schema: 'p4lottery.vault',
      version: 1,
      exportedAt: Date.now(),
      presets: await this.listPresets(),
      settings: await this.getSettings(),
    };
  }

  /** Parse and validate a Vault file. Throws `SchemaError` for PII or schema errors. */
  static parseVault(text: string): { vault: VaultExportV1; stripped: string[] } {
    let raw: unknown;
    try {
      raw = JSON.parse(text);
    } catch {
      throw new SchemaError('Invalid JSON');
    }
    const findings = scanPii(raw);
    if (findings.length) throw new SchemaError('PII_FIELD_REJECTED', findings);
    const o = raw as Partial<VaultExportV1>;
    if (!o || o.schema !== 'p4lottery.vault' || o.version !== 1 || !Array.isArray(o.presets))
      throw new SchemaError('Not a p4lottery Vault v1 file');
    const stripped: string[] = [];
    const presets: VaultPreset[] = [];
    for (const p of o.presets) {
      if (!p || typeof p.id !== 'string' || typeof p.name !== 'string' || typeof p.gameSlug !== 'string')
        throw new SchemaError('Malformed preset');
      const kinds = ['ticket', 'filter', 'wheel', 'paper-trade', 'syndicate'];
      if (!kinds.includes(p.kind)) throw new SchemaError(`Unknown preset kind ${String(p.kind)}`);
      const r = sanitizePresetData(p.kind, p.data);
      stripped.push(...r.stripped.map((k) => `${p.id}.${k}`));
      presets.push({ id: p.id, kind: p.kind, gameSlug: p.gameSlug, name: p.name.slice(0, 40), updatedAt: Number(p.updatedAt) || 0, data: r.data });
    }
    const s = (o.settings ?? {}) as VaultSettings;
    const settings: VaultSettings = {};
    if (typeof s.locale === 'string') settings.locale = s.locale;
    if (s.theme === 'light' || s.theme === 'dark' || s.theme === 'system') settings.theme = s.theme;
    if (s.eraScope === 'active' || s.eraScope === 'all') settings.eraScope = s.eraScope;
    if (typeof s.mobileCap === 'boolean') settings.mobileCap = s.mobileCap;
    return { vault: { schema: 'p4lottery.vault', version: 1, exportedAt: Number(o.exportedAt) || 0, presets, settings }, stripped };
  }

  /** `merge`: UUID upsert with `updatedAt` last-write-wins. `replace`: wipe presets first (UI confirms). */
  async importVault(text: string, mode: 'merge' | 'replace' = 'merge') {
    const { vault, stripped } = P4Storage.parseVault(text);
    if (mode === 'replace') {
      for (const p of await this.listPresets()) await this.backend.table('presets').delete(p.id);
      this.notify('presets');
    }
    const existing = new Map((await this.listPresets()).map((p) => [p.id, p]));
    let added = 0;
    let updated = 0;
    let skipped = 0;
    for (const p of vault.presets) {
      const cur = existing.get(p.id);
      if (cur && cur.updatedAt >= p.updatedAt) {
        skipped++;
        continue;
      }
      await this.putPreset(p);
      if (cur) updated++;
      else added++;
    }
    if (Object.keys(vault.settings).length) await this.setSettings(vault.settings);
    return { added, updated, skipped, stripped };
  }
}

/** Lazy alias check so UI bundles share one scanner. */
export { isSafeAlias as isSafeAliasLazy } from './pii';
