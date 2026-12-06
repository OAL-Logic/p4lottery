# Absurdity Engine: Technical Specification 🧠

## 1. The Chaos Temperature Governor
Sampling "Temperature" ($T$) adapts dynamically when `chaos=True`. The conceptual model defines:
$$T_{active} = T_{base} + \delta_{seismic} + \delta_{solar} + \delta_{lunar} + \delta_{arcano} + \delta_{noosphere}$$

Conceptual delta terms:
- **Seismic Jitter ($\delta_{seismic}$):** $\min(0.5, MaxMag \times 0.1)$ within 1000km.
- **Solar Storm ($\delta_{solar}$):** $+0.3$ if Planetary K-index ($Kp$) $\ge 5.0$.
- **Tidal Drag ($\delta_{lunar}$):** $+0.2$ if Tidal Intensity $> 0.8$ (Syzygy + Perigee).
- **Windfall ($\delta_{arcano}$):** $+0.5$ if Arcano 78 is active in the user's cycle.
- **Noosphere Entropy ($\delta_{noosphere}$):** $+0.2$ if Global Jitter (high-frequency hash drift) is Volatile ($>0.7$).

**Implemented behavior (`engine/modules/environment.py`, `engine/strategies/__init__.py`):**
- `EnvironmentalService.get_jitter()` computes `j_solar = max(0.0, (kp - 4.0) * 0.05) + max(0.0, (f107 - 150.0) * 0.001)` and `j_seismic = max(0.0, (mag - 5.0) * 0.1)`. `BaseStrategy.suggest()` adds `total_boost = j_solar + j_seismic` to `active_temp` when `chaos=True`. Lunar, arcano, and noosphere deltas are not added in `get_jitter()`.
- **Offline external feeds (implemented):** `fetch_solar_kp()` defaults to `3.0`, `fetch_solar_f107()` defaults to `120.0`, and `fetch_seismic_mag()` defaults to `0.0`. Each offline fallback contributes `0.0` to `total_boost`, and exceptions in `suggest()` leave `active_temp` unchanged.
- **Deterministic `T_base = 0` guard:** Required guard (not yet implemented). Currently, `chaos=True` adds `total_boost` even when `temperature == 0`.
- **Upper cap `T_max`:** Required guard (not yet implemented). Neither `get_jitter()` nor `suggest()` caps `active_temp`.

## 2. Atmospheric Physics Layer
Computes exploratory heuristic inputs from local surface weather data:

### Air Density ($\rho$)
$$\rho = \frac{P}{R_{specific} \times T}$$
*Where $P$ is surface pressure (Pa), $T$ is temperature (K), and $R_{specific}$ is 287.058 J/(kg·K).*

### Refractive Index ($N$)
$$N = 77.6 \times \frac{P}{T}$$
*Used as an exploratory heuristic proxy for atmospheric density and moisture conditions.*

## 3. The Non-Euclidean Geometry (Dodecahedron)
Numbers $N \in [lo, hi]$ from `DrawRules.number_range` map to a 20-vertex Dodecahedron graph $G(V, E)$ (`engine/modules/geometry.py`):
- **Mapping:** $v = (N - lo) \bmod 20$. This works for zero-indexed pools (such as 00–99) and arbitrary pool sizes.
- **Adjacency:** For each top-scoring number $A$, its 3 adjacent vertices $v_n$ and their modular aliases $lo + v_n + 20k \le hi$ ($k \ge 0$, excluding $A$) receive a $15\%$ cross-pollination boost (capped at $1.0$).
- **Model:** This applies graph adjacency on the 20-vertex dodecahedron projection as an exploratory heuristic, not physical proximity.

## 4. Survival & Ensemble Pruning
The `survival` meta-strategy implements **Recursive Alpha Pruning**:
1. **Precision Check:** Evaluates the last 10 draws for every registered strategy.
2. **Pruning:** Discards the bottom $25\%$ of strategies.
3. **Weighting:**
   - Rank 1: $2 \times Precision$
   - Rank $n$: $Precision / n$
4. **Convergence:** Runs 500 parallel Monte Carlo samplings on the weighted ensemble to identify **Convergence Zones** (numbers that emerge in $>15\%$ of simulated futures).

## 5. Quantum Annealing Simulation (v9.0)
To escape classical probability traps, `quantum_anneal` employs simulated quantum tunneling:
$$P_{tunnel} = \frac{1}{2} e^{-C_{score} / \beta}$$
*Where $C_{score}$ is the classical frequency score and $\beta$ is the cooling schedule parameter ($0.8$). If pseudo-random collapse value $V_c < P_{tunnel}$, the number "tunnels" through the energy barrier, inverting its score to become highly probable.*

## 6. I Ching Resonance (v9.0)
Maps the number pool to the 64 Hexagrams of the *Book of Changes*.
- **Casting:** Deterministic Yarrow Stalk simulation using the `intent_seed`.
  - Probabilities: Old Yin (1/16), Young Yang (5/16), Young Yin (7/16), Old Yang (3/16).
- **Transformation:** Identifies Primary Hexagram and Transformed Hexagram (based on changing lines: 6 and 9). Active hexagram numbers normalize to the lottery pool and receive an exploratory score boost.

## 7. Intentional Synchronicity (Hashing)
To make sampling deterministic per user context, the engine generates the sampling `seed` via:
$$Seed = \text{SHA256}(\text{Name} + \text{BirthDate} + \text{Topic} + \text{Arcano}) \pmod{2^{32}}$$
This seed governs `numpy.random.default_rng`, making the output a deterministic mathematical fingerprint of the user's input.

## 8. Gematria & Sephirot Logic
- **Mapping:** Chaldean (1-8).
- **Reduction:** Recursive digit summing until $\le 9$. Core Profiles preserve master numbers (11, 22), while Triangle paths reduce them.
- **Negative Sequences:** Detected when $\ge 3$ identical digits appear adjacent in the primary name sequence.
- **Sephirot Tree (v8.0):** Strategy `sefirot` maps numbers to the 10 Sephiroth, 22 Paths, and external harmonics. The Active Sephirah uses $(Day + Month - 1) \pmod{10} + 1$ to weight the exploratory score distribution.

## 9. Adaptive History Sweep (v8.0)
To avoid fixed-window recency bias, `BaseStrategy` runs a localized grid sweep when `--adaptive-window` is active. It evaluates precision over multiple temporal windows (such as 20, 50, or all draws). The sweep selects the sample window with the highest validation hit score.

## 10. Atmospheric Muon Flux Simulation (v9.0)
To add controlled pseudorandom perturbation during ticket generation, `BaseStrategy` runs a simulated pseudorandom single-event-upset bit flip (`engine/modules/cosmic.py:simulate_muon_strike_detailed`). The strike and the live Solar Kp read run only when the caller sets `chaos=True` (CLI `--chaos`). The default run makes no strike and no Kp request.
- **Probability:** Base 0.5% per-ticket chance, increased by $(Kp - 5.0) \times 0.002$ when solar $Kp > 5.0$.
- **Mutation (implemented):** On a strike, the function selects one ticket element and applies a bitwise XOR flip: `new_val = original_val ^ (1 << rand(0, 5))`. It clamps `new_val` to `[lo, hi]` from `DrawRules.number_range`.
- **Duplicate-ball guard (partially implemented):** A linear-probing loop (`((new_val - lo + 1) % (hi - lo + 1)) + lo`) retries up to 10 times to avoid duplicates. Skipping the mutation if a duplicate remains after max retries is a **Required guard (not yet implemented)**.
- **Range-offset XOR mapping:** Mapping `original_val - lo` before XOR and wrapping modulo `(hi - lo + 1)` with `+ lo` is a **Required guard (not yet implemented)**.

## 11. Fibonacci Market Retracement (v10.0)
This exploratory heuristic applies technical analysis (TA) retracement levels to historical frequencies. The engine calculates the All-Time High ($H$) and Low ($L$) frequencies.
$$Range = H - L$$
Support levels occur at:
- $L_{23.6} = H - (Range \times 0.236)$
- $L_{38.2} = H - (Range \times 0.382)$
- $L_{61.8} = H - (Range \times 0.618)$
Numbers with current frequencies $\approx L_i$ receive a score boost under a mean-reversion heuristic.

## 12. Astro-Cartography & Ley Lines (v10.0)
Maps the draw location ($Lat_1, Lon_1$) against a subset of Becker-Hagens planetary grid nodes ($Lat_2, Lon_2$).
- **Haversine Distance ($d$):** Calculates the great-circle distance between the draw location and the nearest node.
- **Geomantic Resonance:** Marks the draw as "Active" when $d < 500\text{km}$.
- **Exploratory $+0.3$ Rule:** When active, an exploratory $+0.3$ score boost applies to numbers with digital roots 3, 6, or 9.

## 13. Advanced Ensembles & Meta-Learning
- **Stacking Ensemble:** A meta-learner that trains a secondary model to weight member strategy predictions based on historical performance.
- **Mutual Information ($I(X;Y)$):** Uses Shannon Entropy to measure probabilistic dependency on recent winning draws, capturing non-linear correlations.
- **Voting Ensemble (`voting`):** A simplified ensemble that calculates the weighted average of multiple member strategies.
- **Regime Switching (`regime`):** Dynamically selects between models based on a Chi-squared ($\chi^2$) test for statistical stability in recent draws.
- **Universal Synapse (`synapse`):** Runs three independent "cylinders" (Statistical, Deep, Chaos) and computes their **Universal Conjunction**. Numbers in the top 10 of all three cylinders receive a $1.5 \times$ Conjunction Boost.

## 14. ML Classifiers (Scikit-Learn)
- **Logistic Regression (`logistic`):** Treats each number as a binary classification target (hit/no-hit) and estimates probabilities from lag features.
- **K-Nearest Neighbors (`knn`):** Uses sequence vectorization to find the $K$ most similar historical draws and aggregates their successor frequencies.

## 15. Void & Cycle Analysis
- **Void Analysis:** Creates spatial heatmaps to identify "Cold Sectors" (quadrants or rows) empty for $\ge 5$ draws. It applies an exploratory mean-reversion score boost to those sectors.
- **Cycle Analysis:** Estimates the mean hit interval for each number via frequency properties. It scores each number by proximity to its individual cycle interval.

## 16. Reincarnation & Global Entropy
- **Reincarnation:** Hashes the target date signature and searches historical draws for the closest match. Numbers from that historical draw receive an exploratory score boost.
- **Global Entropy:** Correlates the draw timeline with simulated or external volatility indices to modulate sampling temperature.

## 17. Advanced Structural Metrics (Power Pack)
The `advanced` strategy scores numbers by their contribution to historical "Structural Harmony" zones. It identifies the 10th-90th percentile "Sweet Spot" for these metrics:
- **Arithmetic Complexity (AC):** Measures the diversity of differences between numbers in a ticket.
- **Digital Root Sum:** Recursive sum of digits until a single digit remains.
- **Unit Sum:** Sum of the last digits (remainders modulo 10).
- **Successive Groups:** Count of adjacent pairs or triplets.
- **Spread:** Absolute distance between the lowest and highest number.

Tickets inside the "Sweet Spot" for all metrics earn a high harmony score. The strategy weights candidate numbers by their participation frequency in those tickets.

## 18. CLI Lazy-Loading Standards
To maintain sub-second CLI startup times across 85+ commands and 50+ strategy modules, `engine/cli/main.py` follows a strict **Lazy Loading** pattern:
- **Eager Imports Forbidden**: No top-level imports of heavy numerical libraries (`pandas`, `numpy`, `scipy`) or command implementation modules.
- **Wrapper Pattern**: Every command registers through a lightweight wrapper function.
- **Internal Import**: Each wrapper imports its implementation and dependencies inside its function body. Python loads heavy modules only when a user invokes that command.

## 19. The Tuning Algorithm (`./p4lottery tune`)
The `tune` command implements an automated **Out-of-Sample Hyperparameter Optimizer**:
1. **Target Selection**: Selects the last $N$ draws as evaluation targets.
2. **Temporal Isolation**: For each target draw $d$, the training window uses only draws $d_{i} < d$ to prevent look-ahead bias.
3. **Grid Sweep**: Iterates through a Cartesian product of:
   - **Strategies**: (e.g., `bayesian`, `weighted`, `spectral`)
   - **Parameters**: (e.g., `alpha0`, `decay`, `minimum_magnitude`)
   - **Structural Filters**: (e.g., `[]`, `['sum_range']`, `['sum_range', 'parity']`)
4. **Scoring**: Computes out-of-sample hit rates, lift (vs. random baseline), and top-N capture rates.
5. **Serialization**: Exports the winning $K$ configurations to a YAML schema compatible with `backtest --config` and `forecast --config`.

## 20. Private Context Injection
The engine supports a local-only "Bring Your Own Data" (BYOD) model for personalized strategies:
- **Detection**: On execution, the CLI searches for `*.local.yaml` files in the root directory (standard: `personal.local.yaml`).
- **Merging**: Values from these files (e.g., `full_name`, `birth_date`) merge into a `personal_data` dictionary.
- **Kwarg Propagation**: The engine passes this dictionary as `**kwargs` to strategy instantiation. `BaseStrategy` filters arguments so strategies without those `__init__` parameters safely ignore them.

---

## 📚 Appendix: Strategy Registry & Concept Mapping

| Strategy Name         | Core Technical Concept            | Reference Section   |
| :-------------------- | :-------------------------------- | :------------------ |
| **`markov`**          | First-order transition matrix     | — (`engine/strategies/`) |
| **`bayesian`**        | Dirichlet-Multinomial posterior   | Section 13          |
| **`weighted`**        | Multi-signal harmonic blend       | Section 13          |
| **`hedge`**           | Lower-tier prize optimization     | Section 17          |
| **`vix_jitter`**      | Market volatility correlation     | Section 1           |
| **`monte_carlo`**     | Resampling & structural filtering | Section 4           |
| **`pattern`**         | Empirical pattern vectorization   | — (`engine/strategies/`) |
| **`momentum`**        | RSI / Relative Strength Index     | Section 11          |
| **`spectral`**        | Fast Fourier Transform (FFT)      | — (`engine/strategies/`) |
| **`streak`**          | Poisson-window appearance count   | — (`engine/strategies/`) |
| **`crowd_avoidance`** | Psychological anti-clustering     | Section 13          |
| **`steiner_wheel`**   | Combinatorial Covering Design     | — (`engine/wheels/`) |
| **`void`**            | Spatial quadrant entropy          | Section 15          |
| **`copairs`**         | Lift-based co-occurrence          | — (`engine/strategies/`) |
| **`cycle`**           | Mean hit interval oscillation     | Section 15          |
| **`mutual_info`**     | Shannon Mutual Information        | Section 13          |
| **`stability`**       | Variance of hit-rate blocks       | — (`engine/strategies/`) |
| **`harmonic`**        | Adjacency × Co-occurrence         | Section 3           |
| **`fisher`**          | Fisher information matrix sensitivity | Section 13      |
| **`primes`**          | Prime density × Lunar harmonics   | Section 1           |
| **`positional`**      | Slot frequency PDF                | — (`engine/strategies/`) |
| **`contagion`**       | Grid neighbor resonance           | Section 3           |
| **`evt_extremes`**    | Extreme Value Theory              | — (`engine/strategies/`) |
| **`nash_equilibrium`** | Game Theory (Equilibrium)        | Section 13          |
| **`hazard_weibull`**  | Weibull survival and conditional hazard of the delay between hits | — (`engine/strategies/statistical/`) |
| **`numerology`**      | Pythagorean date-based reduction  | Section 8           |
| **`trevo_sorte`**     | Birth-day digit reduction and a master table of days, months, and weekdays | — (`engine/strategies/fun/`) |
| **`sacred_manifold`** | Projection of the number grid onto a sphere, weighted by lunar and solar transit azimuths | — (`engine/strategies/fun/`) |
| **`iching`**          | Yarrow stalk hexagram casting     | Section 6           |
| **`kabbalistic`**     | Gematria × Arcanos                | Section 8           |
| **`ley_lines`**       | Haversine distance × Earth Grid   | Section 12          |
| **`noosphere`**       | Global entropy jitter             | Section 1, 16       |
| **`sefirot`**         | Sephirot path mapping             | Section 8           |
| **`solar`**           | NOAA K-index correlation          | Section 1           |
| **`moon_phase`**      | Synodic cycle frequency           | Section 1           |
| **`weather`**         | Air density & Refractive index    | Section 2           |
| **`fibonacci`**       | Market support level retracement  | Section 11          |
| **`zodiac`**          | Astrological elemental mapping    | Section 1           |
| **`biorhythm`**       | Sinusoidal biological cycles      | Section 1           |
| **`lorentz`**         | Strange attractor simulation      | Section 1           |
| **`sentiment`**       | Viral pulse simulation            | Section 16          |
| **`reincarnation`**   | Hashed signature matching         | Section 16          |
| **`entropy_global`**  | Collective high-noise correlation | Section 16          |
| **`gematria`**        | Linguistic root vibration         | Section 8           |
| **`refraction`**      | Atmospheric refraction heuristic  | Section 2           |
| **`geomagnetic`**     | Solar K-Index Volatility          | Section 1           |
| **`archetypes`**      | Numerical Archetypes              | Section 8           |
| **`kinetic`**         | Pseudo-Kinetic bounce             | — (`engine/strategies/`) |
| **`benford_illusion`** | Benford's Law anomaly            | Section 8           |
| **`retrocausality`**  | Quantum Retrocausality            | Section 5           |
| **`tda_topology`**    | Topological Data Analysis         | — (`engine/strategies/`) |
| **`advanced`**        | Structural Health (AC, Root/Unit Sum) | Section 17      |
| **`quantum_anneal`**  | Simulated quantum tunneling       | Section 5           |
| **`synapse`**         | Universal Conjunction             | Section 13          |
| **`regime`**          | Statistical Regime Switching      | Section 13          |
| **`voting`**          | Weighted average ensemble         | Section 13          |
| **`logistic`**        | Logistic Regression (Lag bits)    | Section 14          |
| **`knn`**             | K-Nearest Neighbors similarity    | Section 14          |
| **`survival`**        | Recursive Alpha Pruning           | Section 4           |
| **`transformer`**     | Attention-based deep sequence     | Section 13          |
| **`lstm_gru`**        | Recurrent memory state            | Section 13          |
| **`cnn_1d`**          | 1D Dilated convolutions           | Section 13          |
| **`prob_weighted`**   | Precision-weighted ensemble       | Section 13          |
| **`hybrid`**          | Two-stage filtered sampling       | Section 13          |
| **`stacking`**        | Meta-learner stacking             | Section 13          |
| **`stefan_mandel`**   | Combinatorial cost-arbitrage condensation | Section 4   |
| **`gnn`**             | Graph Convolutional Network (grid-spatial propagation) | Section 13 |
| **`timesfm`**         | Zero-shot foundation-model forecast (Google TimesFM 2.5) | Section 13 |
| **`tabfm`**           | Zero-shot tabular foundation-model classification (TabPFN) | Section 13 |
