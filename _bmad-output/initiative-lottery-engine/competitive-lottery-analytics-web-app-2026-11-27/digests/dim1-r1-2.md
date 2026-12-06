# Dimension 1B: Deep Code, Math & UX Inspection of `bigfatalbear/lottery-analytics-engine` (Round 1 — Researcher 2)

**Repo last pushed:** `2026-11-13T22:13:19Z` · **Accessed:** `2026-11-27`

## 1. Findings as Claims

| # | Claim | Source | Publisher | Pub Date | Accessed | Confidence | Class |
|---|---|---|---|---|---|---|---|
| 1 | Zero-dependency, zero-bundler vanilla ES-module PWA served directly from `main` root on GitHub Pages (`package.json` has 0 deps, requires `node >= 20`). | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/package.json` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `architecture` |
| 2 | Dual-mode Web Worker + Main-Thread fallback (`src/workers/worker.js`): 9 message types (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `BACKTEST`, `MONTE_CARLO`, `CLOSE`, `BENCHMARK`, `CANCEL`) + `PROGRESS` streaming; trims large arrays via `trimAnalysis()` before `postMessage`. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/workers/worker.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `performance` |
| 3 | IndexedDB (`src/js/db.js`) defines 6 object stores (`games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) with secondary indexes (`game`, `createdAt`, `kind`), Promise wrappers, `onversionchange`, and transparent in-memory `Map` fallback. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/db.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `architecture` |
| 4 | Offline-first SWR data ingestion (`src/js/data-loader.js`): immediate IDB read, background `fetchAndStore()` with monotonic contest guard (`incomingLast < cachedLast` rejected) and 25s `AbortController` timeout. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/data-loader.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `performance` |
| 5 | `Object.freeze(GAME_PROFILES)` (`src/js/game-profiles.js`) covers `lotofacil` (1–25, 5×5) and `megasena` (1–60, 10×6), with board geometry (`frameNumbers`, `coreNumbers`), `primes`, and `fibonacci` capped at 60. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/game-profiles.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `architecture` |
| 6 | Pure-function statistics engine (`src/js/statistics.js`): Lanczos `lnGamma` + regularized incomplete gamma for exact upper-tail Chi-Square p-values, delay/gap Z-scores, p10–p90 bands, 5-bucket cycle-stage fresh-share tracking, repetition, consecutive runs, 2D spatial heatmaps. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/statistics.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `features` |
| 7 | 4-pillar heuristic adherence scorer (`src/js/scoring-engine.js`, 0–100): `cycle` (0.30), `repetition` (0.25), `delay` (0.20), `structure` (0.25: sum/even/sequences/primes/spread/frame/fibonacci) via Gaussian & p10–p90 band decay, emitting mandatory anti-gambler's-fallacy warnings. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/scoring-engine.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `features` |
| 8 | Pure inline-SVG zero-dependency charting (`src/js/charts.js`): `barChart`, `histogram`, `scoreRing`, `meter`, `sparkline`, `boardHeatmap` with ARIA labels and `escapeHtml`. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/charts.js` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `features` |
| 9 | Strict-CSP, hash-routed (`#/dashboard`), system-theme-aware (`#0b1220` dark / `#f5f7fb` light) shell (`index.html`), with a monolithic 106.6 KB `src/js/ui.js` view renderer. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/index.html` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `architecture` |
| 10 | Custom Node test suite (8 files under `tests/`), but `.github/workflows/` is absent — daily cron `15 6 * * *` workflow is only a staged template in `docs/update-results.workflow.yml`. | `https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/docs/update-results.workflow.yml` | bigfatalbear (GitHub) | 2026-11-13 | 2026-11-27 | High | `architecture` |

## 2. Key Code Takeaways
- 48 blobs total; `src/js/ui.js` is 106.6 KB (monolithic template string renderer — strong argument for componentized React/TS in our build).
- Worker caps: Monte Carlo 100k sims, Closures 2,000 games, Benchmark 50,000 games.
- `ticketRules.price` is `null` (no built-in pricing/syndicate cost modeling).
