---
id: SPEC-empirical-bias-and-validation-upgrades
companions:
  - brownfield-remediation.md
  - ../../../docs/research/empirical-lottery-bias-and-validation-studies.md
sources: []
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# Empirical Lottery Bias Remediation, Anti-Crowd Scorer, and Validation Stack Upgrades

## Why

**Pain to solve & integrity mandate:** Codebase audits against peer-reviewed lottery research revealed live mathematical and behavioral inversions in `lottery-engine`. `frequency.py` omits without-replacement scaling, under-reporting $\chi^2$ by $2.4\times$ on high-density games like Lotofácil (`15/25`); `nash_equilibrium.py` and `crowd_avoidance.py` invert empirical `lag-1` recency and trailing-`0` biases while conflating per-ball weights with ticket-level bet-slip geometry; and `backtest.py` ranks dozens of strategies without hypergeometric significance or multiple-testing control. Left unfixed, these flaws miscalibrate drum-fairness alarms, steer users toward crowded tickets, and surface noise-fitted backtest winners.

## Capabilities

- **CAP-1 — Payout-Structure Game Metadata**
  - **intent:** System classifies every registered lottery game's payout structure (`parimutuel`, `hybrid`, or `fixed`) so anti-crowd expected-value features gate accurately by game mechanics.
  - **success:** Every adapter in `engine/adapters/` exposes a valid `payout_structure` field on `DrawRules`; fixed-odds games suppress or warn on EV claims, while pari-mutuel and hybrid games explicitly scope anti-crowd protection to pari-mutuel prize tiers.
- **CAP-2 — Research-Grounded Per-Ball Popularity & Lag-1 Weights**
  - **intent:** System scores individual candidate numbers using verified crowd-popularity and sequential-recency effects instead of contradictory heuristics, with `nash_equilibrium` delegating to the unified repaired scorer.
  - **success:** Per-ball anti-crowd scoring applies adaptive calendar bias (`1–31` only when pool ceiling $> 31$, plus `1–12` month tier), normalized bet-slip row decay, a mild contrarian boost strictly for individual `lag-1` numbers, a penalty for multi-week hot streaks, and zero penalty on trailing-`0` digits; `nash_equilibrium` preserves its CLI name by delegating to `crowd_avoidance`; verified by unit tests across sparse (`6/60`), high-density (`15/25`), and multi-pool (`5/69+1/26`) archetypes.
- **CAP-3 — Opt-In Jurisdiction Cultural Priors**
  - **intent:** System isolates unverified regional cultural number biases (such as Brazilian `7, 3, 13`) inside explicit opt-in jurisdiction adapter hooks rather than core defaults.
  - **success:** Default core runs apply zero unverified cultural lucky-number penalties; passing `--regional-priors` (across `./p4lottery suggest`, `combo-rank`, `wheel`, and `observatory`) applies the active jurisdiction adapter's documented priors and attaches an `unverified empirical prior` provenance indicator.
- **CAP-4 — Ticket-Level Anti-Crowd Post-Scorer & Filter**
  - **intent:** User can score and filter candidate tickets against combination-level crowding patterns across ticket generation, ranking, wheeling, and X-Ray inspection flows.
  - **success:** Given a candidate ticket and game layout (`board_cols`), the post-scorer computes multiplicative unpopularity ($\prod F_i$), flags/penalizes geometric diagonal, vertical, and full-row patterns, and blocks or heavily penalizes exact historical winning combinations; wired into `./p4lottery suggest`, `combo-rank`, `wheel`, and `observatory`, and verified across at least three distinct grid layouts (`10-col`, `5-col`, `7-col`).
- **CAP-5 — Without-Replacement Uniformity & Serial-Dependence Diagnostics**
  - **intent:** System evaluates draw-archive uniformity and sequential independence using finite-population statistics calibrated for arbitrary $(N, k)$ lotteries.
  - **success:** Uniformity analysis applies Joe (1993) $\frac{N-1}{N-k}$ $\chi^2$ scaling, finite-population ball $z$-scores, exact `chi2.sf` $p$-values, a cross-game comparable Wilson–Hilferty $Z$-score (with pure-Python fallback), plus lag-1 autocorrelation ($\pm 1.96/\sqrt{N}$) and Ljung–Box $Q$; on `15/25` Lotofácil, adjusted $\chi^2$ equals exactly $2.4\times$ the unadjusted multinomial statistic.
- **CAP-6 — Multi-Strategy Backtest Significance & Data-Snooping Guardrail**
  - **intent:** User can distinguish statistically genuine strategy lift from chance variance and multi-strategy data snooping during walk-forward backtests.
  - **success:** Backtest summaries report exact hypergeometric hit $z$-scores and $p$-values (including FPC $\frac{N-k}{N-1}$), automatically compute Benjamini–Hochberg FDR $q$-values whenever $>1$ strategy is evaluated, and support an optional chronological train/test holdout split (Cox 1975) with zero test-draw leakage into strategy selection.

## Constraints

- **Repair in place:** Fix `frequency.py`, `crowd_avoidance.py`, `nash_equilibrium.py` (delegating to `crowd_avoidance`), `DrawRules`, and `backtest.py` directly rather than shipping parallel v2 shadow modules (see `brownfield-remediation.md`).
- **Universal game-agnostic core:** Zero hardcoded pool sizes, pick counts, or grid widths in core logic; every capability must pass verification across at least 3 distinct archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26).
- **Pari-mutuel honesty gate:** Fixed-odds games must never emit positive EV crowd multipliers; hybrid games must label that anti-crowd scoring protects pari-mutuel top tiers only.
- **Single canonical CLI:** Expose all new flags and outputs (`--regional-priors`, ticket-level anti-crowd scoring) through `./p4lottery` (`suggest`, `combo-rank`, `wheel`, `observatory`) only; no standalone CLIs.
- **Zero PII & citation integrity:** All changes must pass `python3 scripts/check_no_pii.py`; new research citations append to `docs/research/references.bib`.

## Non-goals

- Claiming or implying that any number-selection algorithm alters fair draw probabilities.
- Rebuilding walk-forward time-series slicing from scratch (`engine/services/backtest.py` already slices `df[df["draw_id"] < t_id]`).
- Scraping or acquiring proprietary Caixa Econômica Federal bet-slip microdata.
- Implementing a standalone CLI or new UI framework outside existing `./p4lottery` surfaces.

## Success signal

Running `./p4lottery` diagnostics, backtests, and ticket flows (`suggest`, `combo-rank`, `wheel`, `observatory`) across `br/mega-sena`, `br/lotofacil`, and `us/powerball` produces finite-population-calibrated $\chi^2$ and Wilson–Hilferty $Z$-scores, flags multi-strategy backtest noise via BH-FDR $q$-values, and scores candidate tickets with a ticket-level anti-crowd filter that penalizes geometric lines and exact prior winners while boosting individual `lag-1` balls only on pari-mutuel/hybrid games.

## Assumptions

- Polin et al. (2021)'s 4-row bet-slip decay curve generalizes across arbitrary `board_cols` grid layouts via normalized row index $r / (R - 1)$.
