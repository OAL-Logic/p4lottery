---
id: 4
type: story
title: "Upgrade Uniformity Chi-Squared/ACF Diagnostics & Backtest Significance/FDR"
parent: epic-empirical-lottery-bias-remediation-anti-crowd
covers: [R3, R4]
okrs: []
invariants: []
context: ["engine/modules/frequency.py", "engine/services/backtest.py", "engine/cli/commands/backtest.py", "tests/test_cli_backtest.py", "tests/test_api_backtest.py"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the empirical bias SPEC, capabilities CAP-5 and CAP-6 (companion `brownfield-remediation.md`, sections 2.1 to 2.3 hold the formulas). Requirement IDs cite epic R3 and R4. -->

# Upgrade Uniformity Chi-Squared/ACF Diagnostics & Backtest Significance/FDR

## Description

The uniformity test treats draws as independent draws with replacement. For a game such as Lotofácil 15/25, this overstates the statistic by a factor of 2.4. The backtest reports no significance and no correction for many strategies. This story applies the finite-population formulas and the multiple-testing correction.

## Requirements

- **R3-a — Adjusted statistic:** WHEN `frequency.py` computes the uniformity statistic, it shall multiply the unadjusted statistic by `(N-1)/(N-k)`.
- **R3-b — Lotofácil factor:** WHEN the game is 15/25, the adjusted statistic shall equal 2.4 times the unadjusted statistic.
- **R3-c — Exact p-value:** The module shall compute the p-value with `scipy.stats.chi2.sf` and `N-1` degrees of freedom.
- **R3-d — Ball z-score:** WHEN the module scores one ball, it shall use the finite-population variance.
- **R3-e — Cross-game Z:** The module shall report the Wilson–Hilferty Z-score, with a pure-Python fallback when scipy is absent.
- **R3-f — Serial test:** The module shall report the lag-1 autocorrelation and flag a value above `1.96/sqrt(T)`.
- **R3-g — Portmanteau:** The module shall report the Ljung–Box Q for a stated number of lags.
- **R4-a — Hit significance:** WHEN a backtest summarizes a strategy, it shall report the hypergeometric hit z-score and p-value with the finite-population correction.
- **R4-b — FDR:** WHEN a backtest runs more than one strategy, it shall report Benjamini–Hochberg q-values.
- **R4-c — Single strategy:** WHEN a backtest runs one strategy, it shall report no q-value.
- **R4-d — Holdout:** WHERE the user sets `holdout_ratio`, the backtest shall split the draws in time order and report the holdout result apart.
- **R4-e — Sample size:** WHEN a report shows a statistic, it shall show the sample size `T`.

## Invariants & Boundaries

- Must not change: draw data and the walk-forward rule (`df["draw_id"] < t_id`).
- Must not report a strategy edge without out-of-sample evidence and a corrected q-value (`AGENTS.md`, Scientific Rigor).
- Must not hardcode `N` or `k`. Read them from `DrawRules`.
- Must keep scipy optional where it is optional today.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R3-a, R3-b | a 15/25 history | adjusted equals 2.4 times unadjusted | Numeric test |
| R3-c, R3-d | `br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69 | p-values match a reference calculation to 6 digits | Automated test on 3 archetypes |
| R3-e | scipy import blocked | Z-score returned by the fallback | Automated test |
| R3-f, R3-g | a generated serial-correlated series, then an iid series | flagged; not flagged | Automated test |
| R4-a | one strategy, known hits | z and p equal the reference values | Numeric test |
| R4-b, R4-c | three strategies; one strategy | q-values present; absent | Automated test |
| R4-d | `holdout_ratio=0.2` | last 20% of draws reported apart | Automated test |

Verify: Run `./p4lottery backtest` with three strategies on `br/lotofacil`. The report lists p-values, q-values and the sample size.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/epic-empirical-lottery-bias-remediation-anti-crowd.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/brownfield-remediation.md, sections 2.1 to 2.3

## Notes

- Risk: `medium`. The statistics decide whether a result looks significant. A wrong formula misleads. The router tier rises. The thorough review does not start. Check beyond the criteria: compare one 15/25 result with an independent calculation by hand.
- Assumption: The finite-population factor `(N-1)/(N-k)` follows the spec (Joe, 1993). The builder cites the source in the docstring. The reference values for the tests come from an independent calculation, not from the code under test.
- Assumption: The backtest command is `engine/cli/commands/backtest.py` and the service is `engine/services/backtest.py`. The API route in `tests/test_api_backtest.py` returns the new fields without removing old ones.
