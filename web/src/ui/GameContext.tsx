import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { TOOL_VIEWS, packDraws, type DrawRulesV1, type EraScope, type Ticket, type ToolView, type VaultSettings } from '../contracts';
import { makeFormatter, type Formatter } from '../i18n';
import { P4Storage, type ImportOutcome, type StoredGame } from '../storage';
import { RpcClient } from '../worker/client';
import type { AnalysisResult } from '../engine/analyze';

export type OutcomeChoice = 0 | 1 | 'combined';

/** Bump when `AnalysisResult` gains fields, so cached analyses of an older shape are not reused. Story 7.2: `root` band. Story 7.3: `cooccurrence.pairMatrix`. */
const ANALYSIS_CACHE_SCHEMA = 'a3';

export interface AnalysisParams {
  eraScope: EraScope;
  outcome: OutcomeChoice;
  window: number | 'all';
}

export interface Notice {
  id: string;
  kind: 'stale' | 'error' | 'info';
  key: string;
  params?: Record<string, string | number>;
}

export interface GameCtx {
  rules: DrawRulesV1;
  locale: string;
  fmt: Formatter;
  status: 'loading' | 'ready' | 'empty' | 'error';
  error?: string;
  game: StoredGame | null;
  analysis: AnalysisResult | null;
  analysisBusy: boolean;
  params: AnalysisParams;
  setParams: (p: Partial<AnalysisParams>) => void;
  storage: P4Storage | null;
  rpc: RpcClient | null;
  notices: Notice[];
  online: boolean;
  view: ToolView;
  setView: (v: ToolView) => void;
  settings: VaultSettings;
  setSettings: (p: VaultSettings) => Promise<void>;
  /** Explicit CSV/JSON import through `P4Storage.importDrawFile`; `byteSize` comes from `File.size`. */
  importText: (text: string, filename: string, byteSize?: number) => Promise<ImportOutcome>;
  tickets: Ticket[];
  setTickets: (t: Ticket[]) => void;
  /** Prize per tier key (`main+bonus`) typed by the user for honest EV. */
  prizes: Record<string, number>;
  setPrizes: (p: Record<string, number>) => void;
  trialCap: number | null;
  mounted: boolean;
  syntheticSource: boolean;
  /** Dataset revision the worker is hydrated with (null until INIT completes). */
  workerRev: string | null;
}

const Ctx = createContext<GameCtx | null>(null);
export const useGame = (): GameCtx => {
  const c = useContext(Ctx);
  if (!c) throw new Error('GameProvider missing');
  return c;
};

export const MOBILE_TRIAL_CAP = 25000;

function isConstrained(): boolean {
  if (typeof navigator === 'undefined') return false;
  const mem = (navigator as Navigator & { deviceMemory?: number }).deviceMemory;
  return /iP(hone|ad|od)/.test(navigator.userAgent) || (mem !== undefined && mem <= 2);
}

export function parseView(search: string): ToolView {
  const v = new URLSearchParams(search).get('view');
  return (TOOL_VIEWS as readonly string[]).includes(v ?? '') ? (v as ToolView) : 'dashboard';
}

export function GameProvider({ rules, locale, children }: { rules: DrawRulesV1; locale: string; children: ReactNode }) {
  const fmt = useMemo(() => makeFormatter(locale, rules.currency), [locale, rules.currency]);
  const [mounted, setMounted] = useState(false);
  const [status, setStatus] = useState<GameCtx['status']>('loading');
  const [error, setError] = useState<string>();
  const [game, setGame] = useState<StoredGame | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [analysisBusy, setBusy] = useState(false);
  const [params, setParamsState] = useState<AnalysisParams>({ eraScope: 'active', outcome: 0, window: 'all' });
  const [storage, setStorage] = useState<P4Storage | null>(null);
  const [notices, setNotices] = useState<Notice[]>([]);
  const [online, setOnline] = useState(true);
  const [view, setViewState] = useState<ToolView>('dashboard');
  const [settings, setSettingsState] = useState<VaultSettings>({});
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [prizes, setPrizes] = useState<Record<string, number>>({});
  const [reload, setReload] = useState(0);
  const rpcRef = useRef<RpcClient | null>(null);
  const [rpc, setRpc] = useState<RpcClient | null>(null);
  const [source, setSource] = useState<string>('official');
  const [workerRev, setWorkerRev] = useState<string | null>(null);

  // client-only boundary: storage, worker, view routing
  useEffect(() => {
    setMounted(true);
    setViewState(parseView(window.location.search));
    const onPop = () => setViewState(parseView(window.location.search));
    window.addEventListener('popstate', onPop);
    const on = () => setOnline(navigator.onLine);
    on();
    window.addEventListener('online', on);
    window.addEventListener('offline', on);
    let alive = true;
    let unsync: (() => void) | undefined;
    let opened: P4Storage | undefined;
    const adopt = (st: VaultSettings) => {
      setSettingsState(st);
      applyTheme(st.theme);
      if (st.eraScope) setParamsState((p) => ({ ...p, eraScope: st.eraScope! }));
    };
    void P4Storage.open().then(async (s) => {
      if (!alive) {
        s.close();
        return;
      }
      opened = s;
      setStorage(s);
      // another tab changed settings: re-read them
      unsync = s.onSync((m) => {
        if (m.type === 'settings')
          void s.getSettings().then((st) => {
            if (alive) adopt(st);
          });
      });
      adopt(await s.getSettings());
    });
    const client = new RpcClient();
    rpcRef.current = client;
    setRpc(client);
    return () => {
      alive = false;
      unsync?.();
      opened?.close();
      window.removeEventListener('popstate', onPop);
      window.removeEventListener('online', on);
      window.removeEventListener('offline', on);
      client.dispose();
    };
  }, []);

  // load draws (stored first, then the bundled feed) and hydrate the worker once per revision
  useEffect(() => {
    if (!storage || !rpc) return;
    let alive = true;
    (async () => {
      try {
        setStatus('loading');
        const notes: Notice[] = [];
        const { game: stored, rejected } = await storage.loadGame(rules);
        if (rejected) notes.push({ id: 'stale-contest', kind: 'stale', key: 'fresh.rejectedStale', params: { incoming: rejected.incoming, stored: rejected.stored } });
        if (!alive) return;
        setNotices(notes);
        setGame(stored);
        setSource(stored?.source ?? 'official');
        if (!stored) {
          // tools that need no history (odds, wheels) still run on an empty dataset
          await rpc.init(rules, packDraws(rules, []), 'r0-0-empty');
          if (!alive) return;
          setWorkerRev('r0-0-empty');
          setStatus('empty');
          setAnalysis(null);
          return;
        }
        await rpc.init(rules, stored.draws, stored.datasetRevision);
        if (!alive) return;
        setWorkerRev(stored.datasetRevision);
        setStatus('ready');
      } catch (e) {
        if (alive) {
          setStatus('error');
          setError(e instanceof Error ? e.message : String(e));
        }
      }
    })();
    return () => {
      alive = false;
    };
  }, [storage, rpc, rules, reload]);

  // analysis for the active parameters (cached per game revision)
  useEffect(() => {
    if (status !== 'ready' || !rpc || !storage || !game) return;
    let alive = true;
    const variant = `${ANALYSIS_CACHE_SCHEMA}|${params.eraScope}|${params.outcome}|${params.window}`;
    (async () => {
      setBusy(true);
      const cached = await storage.getAnalysis<AnalysisResult>(rules.slug, game.datasetRevision, variant);
      if (cached) {
        if (alive) {
          setAnalysis(cached);
          setBusy(false);
        }
        return;
      }
      try {
        const res = await rpc.call('ANALYZE', params).promise;
        if (!alive) return;
        setAnalysis(res);
        await storage.putAnalysis(rules.slug, game.datasetRevision, res, variant);
      } catch (e) {
        if (alive && (e as { code?: string }).code !== 'SUPERSEDED' && (e as { code?: string }).code !== 'CANCELLED') setError(String(e));
      } finally {
        if (alive) setBusy(false);
      }
    })();
    return () => {
      alive = false;
    };
  }, [status, rpc, storage, game, params, rules.slug]);

  const setParams = useCallback((p: Partial<AnalysisParams>) => setParamsState((cur) => ({ ...cur, ...p })), []);

  const setView = useCallback((v: ToolView) => {
    setViewState(v);
    const url = new URL(window.location.href);
    if (v === 'dashboard') url.searchParams.delete('view');
    else url.searchParams.set('view', v);
    window.history.pushState({}, '', url);
  }, []);

  const setSettings = useCallback(
    async (p: VaultSettings) => {
      const next = storage ? await storage.setSettings(p) : { ...settings, ...p };
      setSettingsState(next);
      if (p.theme) applyTheme(p.theme);
      if (p.eraScope) setParamsState((cur) => ({ ...cur, eraScope: p.eraScope! }));
    },
    [storage, settings],
  );

  const importText = useCallback(
    async (text: string, filename: string, byteSize?: number): Promise<ImportOutcome> => {
      if (!storage) return { ok: false, code: 'NOT_READY', errors: [] };
      const r = await storage.importDrawFile(rules, text, filename, byteSize);
      if (r.ok) setReload((x) => x + 1);
      return r;
    },
    [storage, rules],
  );

  const constrained = mounted && isConstrained();
  const trialCap = settings.mobileCap === false ? null : settings.mobileCap || constrained ? MOBILE_TRIAL_CAP : null;

  const value: GameCtx = {
    rules,
    locale,
    fmt,
    status,
    error,
    game,
    analysis,
    analysisBusy,
    params,
    setParams,
    storage,
    rpc,
    notices,
    online,
    view,
    setView,
    settings,
    setSettings,
    importText,
    tickets,
    setTickets,
    prizes,
    setPrizes,
    trialCap,
    mounted,
    syntheticSource: source === 'synthetic',
    workerRev,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function applyTheme(theme: VaultSettings['theme']) {
  if (typeof document === 'undefined') return;
  if (theme === 'light' || theme === 'dark') document.documentElement.dataset.theme = theme;
  else delete document.documentElement.dataset.theme;
}
