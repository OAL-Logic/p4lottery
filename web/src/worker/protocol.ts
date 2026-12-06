import type { CompactDraws, CoveringDesignV1, DrawRulesV1, Fence, RpcError, Ticket } from '../contracts';
import type { AnalysisResult, AnalyzeParams } from '../engine/analyze';
import type { BacktestParams, BacktestResult } from '../engine/backtest';
import type { EverWonParams, EverWonResult } from '../engine/everWon';
import type { GenParams, GenResult } from '../engine/generate';
import type { MonteCarloParams, MonteCarloResult } from '../engine/montecarlo';
import type { OddsRow } from '../engine/odds';
import type { DiverseRank, DiversityParams, RankResult } from '../engine/rank';
import type { SimulateParams, SimulateResult, WheelBuildParams, WheelBuildResult } from '../engine/wheels';

export type WorkerKind =
  | 'INIT'
  | 'ANALYZE'
  | 'GENERATE'
  | 'RANK'
  | 'EVER_WON'
  | 'BACKTEST'
  | 'MONTE_CARLO'
  | 'WHEEL'
  | 'ODDS';

/** Interactive operations: a newer request supersedes the older one (latest wins). */
export const LATEST_WINS: WorkerKind[] = ['RANK', 'GENERATE'];

export interface ParamsMap {
  INIT: { rules: DrawRulesV1; draws: CompactDraws; designs?: CoveringDesignV1[] };
  ANALYZE: AnalyzeParams;
  GENERATE: Omit<GenParams, 'lastDraw'>;
  /** Without `diversity` the result is one `RankResult` per input ticket. With it, a diverse Top-N whose entries carry `index`. */
  RANK: { tickets: Ticket[]; diversity?: DiversityParams };
  EVER_WON: EverWonParams;
  BACKTEST: BacktestParams;
  MONTE_CARLO: MonteCarloParams;
  WHEEL: { op: 'build'; params: Omit<WheelBuildParams, 'design'> & { design?: CoveringDesignV1; designKey?: string } } | { op: 'simulate'; params: SimulateParams };
  ODDS: Record<string, never>;
}

export interface ResultMap {
  INIT: { n: number };
  ANALYZE: AnalysisResult;
  GENERATE: GenResult;
  RANK: RankResult[] | DiverseRank[];
  EVER_WON: EverWonResult;
  BACKTEST: BacktestResult;
  MONTE_CARLO: MonteCarloResult;
  WHEEL: WheelBuildResult | SimulateResult;
  ODDS: OddsRow[];
}

export type Request =
  | ({ type: 'CANCEL'; fence: Fence; targetJobId?: number })
  | { [K in WorkerKind]: { type: K; fence: Fence; params: ParamsMap[K] } }[WorkerKind];

/** Integer work counters carried by `PROGRESS` frames: trials for Monte Carlo, tested draws for the backtest. */
export interface ProgressInfo {
  processed: number;
  total: number;
}

export type ResponseOf = Response;
export type Response =
  | ({ type: 'PROGRESS'; fence: Fence; fraction: number } & Partial<ProgressInfo>)
  | { type: 'RESULT'; fence: Fence; kind: WorkerKind; result: unknown }
  | { type: 'ERROR'; fence: Fence; error: RpcError }
  | { type: 'CANCELLED'; fence: Fence };

/** Worker cooperative yield interval in milliseconds. */
export const YIELD_MS = 40;
