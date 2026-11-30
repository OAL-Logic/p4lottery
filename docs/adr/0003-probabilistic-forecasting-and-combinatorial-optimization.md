# ADR-003: Probabilistic Forecasting, Entropic Sampling & Minimal Set Covering Optimization

## Status
**ACCEPTED & IMPLEMENTED** (2026-10-22)

## Context & Problem Statement
Before this enhancement, the `p4lottery` engine had five statistical and algorithmic limitations:
1. **Markov Zero-Probability & Recency Conflation**: The original [`MarkovStrategy`](../../engine/strategies/statistical/markov.py) computed transitions from raw co-occurrence counts $N(i,j)$. This produced zero probabilities for unobserved transitions and weighted old draws equally with recent draws.
2. **Absence of Parametric Delay Modeling**: Delay metrics existed, but the engine lacked a **Survival Analysis / Hazard Rate** model ($h(t)$). Without it, the engine could not distinguish memoryless renewal processes ($\gamma \approx 1$) from statistical aging or wear-out ($\gamma > 1$).
3. **Unstable Sampling & Loss of Entropic Control**: Sampling used an ad-hoc power law (`raw ** (1.0 / temp)`). That formula was numerically unstable near zero and could not calibrate to a target Shannon information entropy.
4. **Sub-optimal Combinatorial Wheels**: The [`WheelingEngine`](../../engine/modules/wheels_wrg.py) relied strictly on a greedy set-cover heuristic, producing ticket sets $15\%\text{--}25\%$ larger than the theoretical minimum.
5. **Static Hardcoded Filter Bounds**: Historical filters in [`tier4_historical.py`](../../engine/modules/filters/tier4_historical.py) used static bounds (for example, sum $\in [100, 250]$), causing false rejections across diverse `DrawRules` configurations and multi-bets.

---

## Decision Drivers & Mathematical Foundations

### 1. Dirichlet Prior Smoothing & Exponential Half-Life (Markov)
We model transitions from ball $i$ in draw $t$ to ball $j$ in draw $t+1$ with a symmetric conjugate **Dirichlet Prior**. Let $K$ be the pool size from `DrawRules.number_range` and $T = \text{draws} - 1$ be the transition count.

First, define the exponentially decayed co-occurrence weight:
$$W(i, j) = \sum_{t=0}^{T-1} w_t \cdot \mathbb{I}(i \in D_t, j \in D_{t+1})$$
where:
* $w_t = \exp\left( -\frac{\ln 2}{\tau_{1/2}} (T - 1 - t) \right)$ applies half-life decay when `half_life` $\tau_{1/2} > 0$ (default $\tau_{1/2} = 150.0$ draws), or $w_t = 1$ otherwise.
* $\alpha_{\text{eff}} = \max(\alpha / K, 10^{-6})$ sets the symmetric prior pseudocount (default $\alpha = 1.0$).

In [`MarkovStrategy.score()`](../../engine/strategies/statistical/markov.py), each row adds $K \alpha_{\text{eff}}$ once outside the sum over $k$ (equivalently, adds $\alpha_{\text{eff}}$ to each term inside the sum):
$$P(j \mid i) = \frac{W(i, j) + \alpha_{\text{eff}}}{\left( \sum_{k=1}^{K} W(i, k) \right) + K \alpha_{\text{eff}}} = \frac{W(i, j) + \alpha_{\text{eff}}}{\sum_{k=1}^{K} \left( W(i, k) + \alpha_{\text{eff}} \right)}$$

Summing across all $K$ target balls confirms row normalization:
$$\sum_{j=1}^{K} P(j \mid i) = \frac{\sum_{j=1}^{K} W(i, j) + K \alpha_{\text{eff}}}{\sum_{k=1}^{K} W(i, k) + K \alpha_{\text{eff}}} = 1$$

Every conditional row $P(\cdot \mid i)$ lies on the probability simplex. The engine averages $P(j \mid i)$ over balls $i$ in the most recent draw and normalizes scores to $[0, 1]$.

```mermaid
flowchart TD
    subgraph S1["Historical Draws Pipeline"]
        D1["Draw t (Balls Extracted)"] -->|"Transition Matrix W(i,j)"| D2["Draw t+1"]
        Decay["Temporal Decay: w_t = exp(-ln2/150 * (T-1-t))"] -.->|Weighting| D2
    end

    subgraph S2["Bayesian Regularization"]
        D2 --> Dir["Conjugate Dirichlet Prior: alpha_eff = max(alpha/K, 1e-6)"]
        Dir --> Simplex["Row-Normalized Simplex: sum_j P(j | i) = 1"]
    end

    subgraph S3["Inference on Most Recent Draw"]
        LastDraw["Last Draw D_T: {ball_1 ... ball_m}"] --> Merge["Posterior Mean Aggregation: 1/m sum(P(j | ball_r))"]
        Simplex --> Merge
        Merge --> Scores["Min-Max Normalized Scores [0, 1]"]
    end
```

---

### 2. Weibull Hazard Survival Modeling for Delays (`hazard_weibull`)
We model the inter-appearance gap $T$ using continuous survival analysis:
$$S(t) = P(T > t) = \exp\left( -(t / \lambda)^\gamma \right)$$
$$h(t) = \frac{f(t)}{S(t)} = \frac{\gamma}{\lambda} \left( \frac{t}{\lambda} \right)^{\gamma - 1}$$

Shape parameter $\gamma$ defines three qualitative hazard regimes:
* $\gamma > 1$: Hazard rate increases with delay (aging or wear-out tension; lower for $d \le \mu$ and elevated for $d > \mu$).
* $\gamma = 1$: Constant hazard rate $h(t) = 1/\lambda$ (memoryless exponential renewal process).
* $\gamma < 1$: Hazard rate decreases with delay (clustered or bursty process; highest right after a hit and decays as $d$ grows).

[`HazardWeibullStrategy.score()`](../../engine/strategies/statistical/hazard_weibull.py) implements the model with four numerical safeguards:
* **Next-Draw Horizon**: For current delay $d \ge 0$, the engine evaluates $h(t)$ at $t = d + 1 \ge 1$.
* **Bounded Moment Fit**: It fits $\gamma = \text{clip}(\text{CV}^{-1.086}, 0.5, 3.5)$ and $\lambda = m / \max(\Gamma(1 + 1/\gamma), 10^{-4})$ from historical gaps.
* **Empirical Blend**: It clips $h_{\text{weibull}}$ to $[0, 1]$ and blends it with Laplace-smoothed empirical hazard $h_{\text{emp}}$ using `blend_weight` (default `0.5`).
* **Low-History Fallback**: Numbers with fewer than 2 historical hits fall back to baseline probability $p_0 = \text{pick\_count} / K$.

**Known limitation / required guard**:
* For continuous $t \to 0^+$ with $\gamma < 1$, $h(t)$ diverges to $+\infty$ because $\gamma - 1 < 0$.
* Evaluating at discrete next-draw time $t = d + 1 \ge 1$ prevents division by zero at $d = 0$ inside `HazardWeibullStrategy`.
* Any direct continuous evaluation at raw delay $d$ requires the clamp $t = \max(d, \varepsilon)$ with $\varepsilon > 0$.
* The diagram below maps conceptual $(\gamma, d)$ regimes; the code computes a continuous blended score without discrete branching on $d > \mu$.

```mermaid
stateDiagram-v2
    [*] --> BallExtracted: Draw Event
    BallExtracted --> IntervalTracking: Reset Delay d=0
    IntervalTracking --> EvaluatingTension: Next Draw Without Ball (d = d + 1)
    EvaluatingTension --> BaselineFallback: Historical Hits < 2 (p0 = k / K)
    EvaluatingTension --> CalculatingMoments: Historical Hits >= 2 (t = d + 1 >= 1)
    CalculatingMoments --> HazardWeibull: Fit Clipped gamma in [0.5, 3.5] and lambda
    HazardWeibull --> HighTensionScore: gamma > 1 and d > mu (Overdue Aging)
    HazardWeibull --> EarlyAgingScore: gamma > 1 and d <= mu (Early Aging)
    HazardWeibull --> NeutralScore: gamma approx 1 (Memoryless Renewal)
    HazardWeibull --> BurstyDecayScore: gamma < 1 (Bursty / Clustered Decay)
    BaselineFallback --> [*]
    HighTensionScore --> [*]: Blend with h_emp and Normalize
    EarlyAgingScore --> [*]: Blend with h_emp and Normalize
    NeutralScore --> [*]: Blend with h_emp and Normalize
    BurstyDecayScore --> [*]: Blend with h_emp and Normalize
```

---

### 3. Entropic Softmax Sampling & Dynamic $\tau^*$-Solver
To map strategy scores $s_i$ to sampling probabilities without numerical overflow, the engine uses shift-invariant softmax:
$$p_i(\tau) = \frac{\exp\left( \frac{s_i - \max(s)}{\tau} \right)}{\sum_j \exp\left( \frac{s_j - \max(s)}{\tau} \right)}$$

For non-constant scores, Shannon entropy $H(\tau) = -\sum_i p_i(\tau) \ln p_i(\tau)$ increases strictly with temperature $\tau$ across $(\ln m_{\max}, \ln N)$. Here $m_{\max}$ is the count of numbers tied at $\max(s)$.

[`_calibrate_temperature_for_entropy()`](../../engine/strategies/__init__.py) and [`_weighted_sample()`](../../engine/strategies/__init__.py) execute this workflow when a user supplies `--target-entropy` $H^*$:
* **Positive-Target Gate**: `_weighted_sample()` calls calibration only when `target_entropy is not None` and `target_entropy > 0`; values $H^* \le 0$ fall back to `eff_tau = max(temperature, 1e-4)`.
* **Target Clamping**: `_calibrate_temperature_for_entropy()` clamps $H^*$ into $[10^{-6}, \ln(N) - 10^{-5}]$.
* **Bracket Expansion**: The solver starts at $[\tau_{\text{low}}, \tau_{\text{high}}] = [10^{-4}, 50.0]$ and doubles $\tau_{\text{high}}$ up to 5 times (max $1600.0$) until $H(\tau_{\text{high}}) \ge H^*$.
* **Bounded Bisection**: The loop runs up to `max_iter = 35` steps, exits early when $|H(\tau_{\text{mid}}) - H^*| < 10^{-4}$, and otherwise returns the final midpoint.
* **Equal-Score Input**: Constant scores produce $p_i(\tau) = 1/N$ and $H(\tau) = \ln(N)$ for all $\tau > 0$; the loop completes all 35 iterations, returns $\tau \approx 10^{-4}$, and still outputs uniform probabilities.

**Required guard (not yet implemented)**:
* Reject or warn explicitly when $H^* \le 0$, $H^* > \ln(N)$, $H^* < \ln(m_{\max})$, or $N \le 1$ instead of silently clamping or falling back.
* Add an equal-score short-circuit ($\max(s) - \min(s) \le \varepsilon$) that returns uniform probabilities immediately without 35 bisection iterations.
* Surface a non-convergence warning when `max_iter` expires before meeting `tol` or when 5 upper-bound doublings fail to bracket $H^*$.

```mermaid
flowchart LR
    A["Target Entropy H*"] --> G0{"H* > 0?"}
    G0 -- "No" --> FB["Fallback: eff_tau = max(temp, 1e-4)"]
    G0 -- "Yes" --> CL["Clamp H* to [1e-6, ln(N) - 1e-5]"]
    CL --> EXP["Expand tau_high <= 5x from 50.0"]
    EXP --> B["Bisection Step: tau_mid = (tau_low + tau_high) / 2"]
    B --> C["Softmax Evaluation: p_i(tau_mid) and H(tau_mid)"]
    C --> D{"abs(H - H*) < 1e-4 or iter >= 35?"}
    D -- "No: H < H*" --> E["tau_low = tau_mid"]
    D -- "No: H > H*" --> F["tau_high = tau_mid"]
    E --> B
    F --> B
    D -- "Yes" --> G["Return tau_mid (Calibrated tau*)"]
    G --> H2["Shift-Invariant Sampling Probabilities"]
    FB --> H2
```

---

### 4. Minimal Covering Designs via Mixed-Integer Linear Programming (MILP)
To find the minimal ticket set that guarantees $t$ matches when $m$ numbers in a pool of size $v$ hit:
$$\min \sum_{j=1}^P x_j \quad \text{subject to} \quad \sum_{j=1}^P A_{i, j} x_j \ge 1 \quad \forall i \in \{1, \dots, M\}, \quad x_j \in \{0, 1\}$$
where $A_{i, j} = 1$ if $|\text{Ticket}_j \cap \text{Target}_i| \ge t$, $M = \binom{v}{m}$, and $P \le \binom{v}{k}$.

[`WheelingEngine`](../../engine/modules/wheels_wrg.py) and [`engine/wheels/abbreviated.py`](../../engine/wheels/abbreviated.py) implement the following limits and fallbacks:
* **Bitmask Pool Limit**: `WheelingEngine.__init__` raises `ValueError` when $v > 64$ because bitmasks use `uint64`.
* **Solver Time Limit**: `reduce_tickets_milp()` calls `scipy.optimize.milp` (HiGHS) with `options={"time_limit": time_limit_sec}` (default `12.0` seconds).
* **Size Guard & Fallback**: `reduce_tickets_milp()` falls back to greedy set cover when $P \cdot M > 1{,}500{,}000$, on solver failure or timeout, or on exception.
* **Auto Dispatcher Threshold**: `reduce_tickets()` invokes MILP in `method="milp"` or `method="auto"` (`target_coverage >= 0.999`) only when $P \cdot M \le 1{,}000{,}000$; larger instances run greedy reduction.
* **Abbreviated Greedy Module**: `generate_abbreviated_wheel()` in `engine/wheels/abbreviated.py` uses randomized greedy covering (not MILP), clamps $t \le k$, and truncates pools above $v = 20$.

**Required guard (not yet implemented)**:
* Enforce full covering-design parameter validation $1 \le t \le \min(k, m) \le v$ and $k \ge 1$ in `WheelingEngine`.
* Check $P \cdot \binom{v}{m}$ via `math.comb(v, m)` before materializing `combinations(range(1, v + 1), m)` in memory.
* Add a large-pool metaheuristic fallback (for example, simulated annealing or local search) when full subset enumeration or $v > 64$ exceeds limits.
* Map arbitrary `DrawRules.number_range` offsets cleanly instead of assuming 1-based bit shifts (`num - 1`).

```mermaid
graph TD
    Params["Wheel Inputs: pool v <= 64, ticket size k, guarantee t-if-m"] --> Guard{"P * M <= threshold?"}
    Guard -- "No: Exceeds 1.0M / 1.5M" --> Greedy["Greedy Set-Cover Fallback"]
    Guard -- "Yes" --> MatrixA["Sparse Bipartite Incidence Matrix A (CSC)"]
    MatrixA --> MILP["SciPy HiGHS Solver (time_limit = 12.0 s)"]
    MILP --> Check{"res.success and non-empty?"}
    Check -- "Yes" --> OptimalSubset["Exact Minimal Covering Wheel"]
    Check -- "No: Timeout / Error" --> Greedy
```

---

### 5. Hypergeometric Filter Validation (Purged Out-of-Time)
We replaced static bounds with theoretical hypergeometric distribution moments for pick size $k$ and pool range $[lo, hi]$ ($N = hi - lo + 1$):
$$\mathbb{E}[\text{Sum}] = k \cdot \frac{lo + hi}{2}$$
$$\text{Var}[\text{Sum}] = \frac{k(N - k)}{N - 1} \cdot \frac{N^2 - 1}{12}$$
$$\text{Filter Range} = [\mathbb{E} - 2.8\sigma, \mathbb{E} + 2.8\sigma]$$

---

## Verification & Test Evidence

Dedicated automated test suites in `tests/` cover these implementations:
* [`tests/test_strategy_hazard_weibull_and_markov.py`](../../tests/test_strategy_hazard_weibull_and_markov.py): Tests Dirichlet regularized Markov transitions and Weibull hazard estimation.
* [`tests/test_entropy_sampling.py`](../../tests/test_entropy_sampling.py): Tests temperature calibration convergence and entropy constraint accuracy.
* [`tests/test_priority3_milp_and_filters.py`](../../tests/test_priority3_milp_and_filters.py): Tests 100% guarantee verification of MILP wheels and hypergeometric sum validation.
* **PII Guardrail:** Full pass on `python3 scripts/check_no_pii.py`.
