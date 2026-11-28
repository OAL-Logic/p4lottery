# Brownfield Remediation & Mathematical Specification Companion

Companion to `SPEC.md` (`SPEC-empirical-bias-and-validation-upgrades`). Holds file-level remediation targets and exact mathematical formulas referenced by `CAP-1` through `CAP-6`.

---

## 1. File-Level Remediation Map

| Target File | Current Defect / Gap | Required Remediation | Capability |
|---|---|---|---|
| `engine/adapters/__init__.py` & `engine/adapters/{br,us,eu}/*.py` | `DrawRules` has `board_cols` but no payout-structure metadata | Add `payout_structure: Literal["parimutuel", "hybrid", "fixed"] = "parimutuel"` (and optional `parimutuel_tiers`) across all adapters | `CAP-1` |
| `engine/strategies/statistical/crowd_avoidance.py` | Penalizes `n % 5 == 0` (contradicting Chernoff 1981 / Ziemba 1986 on trailing `0`); hardcodes `lucky_set` in core; no row decay; no lag-1/hot-hand handling | Remove trailing-`0` penalty; move unverified `lucky_set` to opt-in adapter hooks; add normalized row decay (Polin 2021), adaptive `1–31`/`1–12` calendar weight, individual `lag-1` contrarian boost + multi-week hot-hand penalty (Suetens 2016) | `CAP-2`, `CAP-3` |
| `engine/strategies/statistical/nash_equilibrium.py` | Penalizes `last_draws` claiming humans repeat `t-1` (backwards vs. Clotfelter & Cook 1993 / Suetens 2016); penalizes `n % 10 == 0`; duplicates `crowd_avoidance` | Delegate directly to repaired `crowd_avoidance.py` scorer, preserving CLI strategy name and leaderboard/backtest compatibility | `CAP-2` |
| New ticket-level module (e.g., `engine/modules/anti_crowd.py` or filter tier) + CLI commands (`suggest`, `combo-rank`, `wheel`, `observatory`) | No ticket-level geometric or exact-history crowding scorer (`BaseStrategy` only returns per-ball `dict[int, float]`) | Implement dedicated ticket-level post-scorer/filter evaluating $\prod F_i$, diagonal/vertical/full-row geometry via `BoardGeometry(board_cols)`, and exact historical winning tuple penalty (Polin 2021; Polin & Benisaac 2023); wire scorer + `--regional-priors` opt-in flag into `./p4lottery suggest`, `combo-rank`, `wheel`, and `observatory` | `CAP-3`, `CAP-4` |
| `engine/modules/frequency.py` | Lines 104–119 use unadjusted multinomial `stats.chisquare(counts.values)` and binomial `z_scores` (2.4× error on `15/25` Lotofácil); no lag-1 ACF / Ljung–Box | Apply Joe (1993) $\frac{N-1}{N-k}$ scaling to $\chi^2$, exact finite-population ball $z$-scores, exact `scipy.stats.chi2.sf` $p$-value, Wilson–Hilferty cross-game $Z$-score (+ pure-Python fallback), and lag-1 ACF ($\pm 1.96/\sqrt{N}$) + Ljung–Box $Q$ | `CAP-5` |
| `engine/services/backtest.py` | Expanding-origin walk-forward already works (`df[df["draw_id"] < t_id]`), but `_summarize()` lacks hypergeometric $z/p$, BH-FDR $q$-values, and holdout split | Extend `_summarize()` with hypergeometric hit $z$-score & $p$-value (with FPC), automatic Benjamini–Hochberg FDR $q$-values when `len(strategy_names) > 1`, and optional chronological `holdout_ratio` split (Cox 1975) | `CAP-6` |

---

## 2. Exact Mathematical Contracts

### 2.1 Without-Replacement Uniformity $\chi^2$ & Wilson–Hilferty $Z$ (`CAP-5`)
For $T$ draws of $k$ balls from a pool of size $N$ ($\nu = N - 1$, $E_i = T k / N$):
$$X^2_{\text{adj}} = \frac{N - 1}{N - k} \sum_{i=1}^{N} \frac{(O_i - E_i)^2}{E_i} \;\dot{\sim}\; \chi^2_{\nu}$$
- **Exact $p$-value (primary):** $p = 1 - F_{\chi^2_\nu}(X^2_{\text{adj}})$ via `scipy.stats.chi2.sf(chi2_adj, dof)`.
- **Cross-game comparable $Z$-score (and pure-Python fallback):**
  $$Z_{\text{WH}} = \frac{(X^2_{\text{adj}} / \nu)^{1/3} - \left(1 - \frac{2}{9\nu}\right)}{\sqrt{\frac{2}{9\nu}}} \;\dot{\sim}\; \mathcal{N}(0, 1)$$
- **Exact finite-population per-ball $z$-score:**
  $$z_i = \frac{O_i - E_i}{\sqrt{T \cdot \frac{k}{N}\left(1 - \frac{k}{N}\right)}}$$

### 2.2 Serial Independence (`CAP-5`)
- **Lag-1 autocorrelation band (Bartlett, 1946):** Flag if $|r_1| > 1.96 / \sqrt{T}$.
- **Joint portmanteau (Ljung & Box, 1978):** $Q = T(T+2)\sum_{\ell=1}^{m} \frac{r_\ell^2}{T - \ell} \;\dot{\sim}\; \chi^2_m$.

### 2.3 Hypergeometric Backtest Significance & BH-FDR (`CAP-6`)
- **Per-ticket hit moments (Johnson, Kemp, & Kotz, 2005):** For ticket pick size $n$, draw size $D$, pool $N$:
  $$\mu = n\frac{D}{N}, \qquad \sigma^2 = n\frac{D}{N}\left(1 - \frac{D}{N}\right)\left(\frac{N - n}{N - 1}\right)$$
- **Multi-strategy FDR (Benjamini & Hochberg, 1995):** For $M > 1$ strategies sorted by $p_{(1)} \le \dots \le p_{(M)}$, $q_{(i)} = \min_{j \ge i}\left(\min\left(1,\; \frac{M}{j}\, p_{(j)}\right)\right)$.
