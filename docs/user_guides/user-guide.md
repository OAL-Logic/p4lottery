# Absurdity Engine: Master User Guide 🔮

Welcome to the **Universal Synapse** (v10.0). This engine is designed for explorers who believe that the boundary between "random chance" and "ordered chaos" is thinner than it looks.

## 🚀 Quick Start: Top Workflows

### 1. The Daily Pilot (Auto-Selection)
**Best for:** Pragmatic players who want an out-of-sample configuration sweep for today.
```bash
# Step 1: Discover the top-ranked configuration for your game
./p4lottery tune br/lotofacil --draws 30 -o tuned/lotofacil.yaml

# Step 2: Generate today's ticket using that tuned configuration
./p4lottery forecast br/lotofacil --config tuned/lotofacil.yaml --explain
```
*How it works:* `tune` runs an out-of-sample sweep across strategies, parameters, and filters over the last 30 draws. `forecast` applies the top-ranked configuration from that sweep.

### 2. The Daily Diagnostic (The Standard Path)
**Best for:** Most users, every day.
```bash
./p4lottery daily br/lotofacil
```
*How it works:* It runs a 5-stage pipeline checking statistical regimes, GO/NO-GO conditions, and an ensemble forecast.

### 3. The Private Profile (Secure Personalization)
**Best for:** Using personal data without leaking it.
1. Create a file named `personal.local.yaml` in the project root.
2. Add your private data:
   ```yaml
   full_name: "Your Full Name"
   birth_date: "1990-01-01"
   ```
3. Run any esoteric strategy:
   ```bash
   ./p4lottery suggest br/lotofacil --strategy kabbalistic
   ```
*How it works:* It creates a personal seed from your name, birth date, and target date. The engine automatically loads git-ignored `*.local.yaml` files into strategies like `kabbalistic`, `numerology`, and `biorhythm`.

### 4. The Alpha Pack (Survival Mode)
**Best for:** Players who want to track recent backtest momentum.
```bash
./p4lottery suggest mega-sena --strategy survival
```
*How it works:* It evaluates the last 10 draws, prunes lower-scoring strategies, and runs a Monte Carlo simulation.

### 5. The Chaos Storm (Environmental OSINT)
**Best for:** Exploratory runs using live environmental feeds.
```bash
./p4lottery suggest mega-sena --strategy solar,moon_phase,weather
```
*How it works:* It blends geomagnetic K-index values, lunar phase data, and atmospheric readings as exploratory weighting inputs.

---

## 📊 Visual Board Mapping
The engine provides deep spatial visualization of draw patterns.

- **`./p4lottery board <game> --view heatmap`**: Shows a global frequency heatmap with color gradients.
  - **[BOLD RED]**: Top 10% most frequent numbers.
  - **[BOLD YELLOW]**: Warm numbers.
  - **[GREEN]**: Normal frequency.
  - **[BLUE]**: Cool numbers.
  - **[DIM]**: Cold numbers.
  - Use **`--numbers "1 13 32"`** to mark specific numbers on the board for visual comparison.

- **`./p4lottery backtest <game> --map`**: Runs a backtest and renders a historical heatmap for each draw. It highlights which drawn numbers were hot or cold at that point in time.

---

## 🧙 The Wizard (Recommended)
If you are new, just run `./p4lottery wizard`. It now features:
1. **Numeric Selection**: No more typing long lottery IDs. Just type the index number.
2. **Contextual Help**: Guidance on what each mode (Suggest, Wheel, Backtest) does.
3. **Smart Defaults**: Suggests reasonable parameters based on the lottery's rules.

---

## 🔬 Confidence Scores
Every strategy reports a **Confidence Score (0.0 — 1.0)** formatted in `engine/cli/utils.py`:
- **[BOLD GREEN] > 0.8**: Very high internal strategy confidence.
- **[GREEN] 0.6 — 0.8** (`> 0.6` to `0.8`): High internal strategy confidence.
- **[YELLOW] 0.4 — 0.6** (`> 0.4` to `0.6`): Moderate internal strategy confidence.
- **[ORANGE] 0.2 — 0.4** (`> 0.2` to `0.4`): Low internal strategy confidence.
- **[RED] <= 0.2**: Very low confidence; the series resembles high-entropy noise.

---

## 🛠️ Expert Flag Reference

| Flag | Purpose | Example |
| :--- | :--- | :--- |
| `--count` | Number of tickets to generate | `--count 5` |
| `--temp` | Chaos factor (0=Deterministic, 1=Balanced) | `--temp 0.8` |
| `--target-date` | Target draw date (`YYYY-MM-DD`) for temporal and esoteric alignment | `--target-date 2026-05-01` |
| `--full-name` | Personalized vibration seeding | `--full-name "Operator D"` |
| `--filters` | Structural harmony rules | `--filters balanced` |
| `--limit` | Focus only on the last N draws | `--limit 30` |
| `--adaptive-window` | Sweeps history limits to find optimal signal | `--adaptive-window` |

### 🔬 The "Backtester" Command
Test how a strategy *would* have performed over a historical range:
```bash
./p4lottery backtest mega-sena --strategy survival --prev 1-10 --map
```

### 📈 Additional Tools & Commands
- **`./p4lottery analyze <game>`**: Generate a 14-chart dashboard (frequency, recency, gap).
- **`./p4lottery portfolio <game>`**: Balanced tickets across Statistical, Chaos, and Deep tiers.
- **`./p4lottery wheel <game>`**: Combinatorial covering designs for conditional prize-tier guarantees.
- **`./p4lottery optimize <game>`**: Grid-search to compare Strategy/Limit/Temp combinations.

---

## 🔬 Diagnostic Terminal (Advanced)

These commands turn the CLI into a **pattern diagnostic terminal**. They measure whether recent historical draws show detectable statistical structure.

### Morning digest (recommended daily command)
```bash
./p4lottery daily br/lotofacil                    # full 5-stage pipeline: regime+scan+EV+ticket+oracle
./p4lottery daily br/lotofacil --persona mystic   # oracle in mystic persona
```
*How it works:* It chains the core diagnostic stages into one sequence. You review the statistical regime and estimated expected value (EV) before generating tickets.

### Cron alert monitor
```bash
./p4lottery alert br/lotofacil                           # GO-STRONG + regime-shift by default
./p4lottery alert br/lotofacil --condition go,chi2-alarm # custom conditions
```
*How it works:* It acts as a passive monitor that exits with a non-zero code unless configured alert conditions trigger. Use it in automation scripts.

### Weekly performance summary
```bash
./p4lottery weekly br/lotofacil               # 7-day summary from logs
./p4lottery weekly br/lotofacil --weeks 2     # last 2 weeks
./p4lottery weekly br/lotofacil --export-md reports/br/lotofacil/weekly.local.md
```

Reads `data/draw_log.jsonl` + `data/ticket_log.jsonl` to show:
- Confidence/entropy/chi² sparkline trends
- Tickets generated and hit counts against actual draws
- Best hit, avg hits, regime stability summary

### Hit-check tickets against actual draws
```bash
./p4lottery hitcheck br/lotofacil             # compare logged tickets vs latest draw
./p4lottery hitcheck br/lotofacil --draws 5  # check vs last 5 draws
./p4lottery hitcheck br/lotofacil --since 2026-05-01
```

`./p4lottery forecast` and `./p4lottery daily` automatically log generated tickets to `data/ticket_log.jsonl`.

### Watchlist — batch tracking across multiple games
```bash
./p4lottery watchlist add br/lotofacil      # track a game
./p4lottery watchlist add br/mega-sena      # add more
./p4lottery watchlist list                  # show all tracked games + added date
./p4lottery watchlist status                # last-logged verdict/score/regime per game
./p4lottery watchlist run                   # full morning digest for each tracked game
./p4lottery watchlist run --mode alert      # alert check across all; exit 0 if any triggered
./p4lottery watchlist run --mode scan       # compact GO/NO-GO table for all games
./p4lottery watchlist remove br/mega-sena   # stop tracking a game
```

### One-liner entry point
```bash
./p4lottery next br/lotofacil          # scan conditions + consensus ticket in one command
./p4lottery next br/lotofacil --quiet  # just the numbers (cron-friendly)
```
*How it works:* It runs the condition scan and generates a consensus ticket in one step. It skips verbose reports and outputs tickets when the scan returns GO.

### Condition scan (GO/NO-GO)
```bash
./p4lottery scan br/lotofacil                    # 6-layer pre-draw conditions check
./p4lottery scan br/lotofacil --suggest          # auto-generate ticket if GO
```
*How it works:* It evaluates environmental noise, rolling score stability, and chi-squared fairness across 6 analytical layers before suggesting tickets.

### Weighted ensemble ticket
```bash
./p4lottery forecast br/lotofacil                        # default 6-strategy group
./p4lottery forecast br/lotofacil --strategies fast      # fast 3-strategy group
```
*How it works:* It combines multiple strategies into a weighted ensemble. Each strategy's weight reflects its recent historical backtest performance.

### Strategy diagnostic leaderboard
```bash
./p4lottery leaderboard br/lotofacil                     # default strategy group
./p4lottery leaderboard br/lotofacil --strategies statistical
```
*How it works:* It measures rolling confidence-score variance across strategies. This highlights which strategies produce stable scores versus high-variance noise.

### Empirical calibration (real hit rates)
```bash
./p4lottery calibrate br/lotofacil                        # default group, 15 draws
./p4lottery calibrate br/lotofacil --draws 30             # more draws = more reliable
```
*How it works:* It runs out-of-sample walk-forward backtests over recent draws. You see how many numbers each strategy matched against actual historical outcomes.

### Signal-to-Noise dashboard
```bash
./p4lottery signal br/lotofacil                          # rolling stability sparklines
```
*How it works:* It computes rolling confidence stability and entropy sparklines over time. This tracks whether recent strategy outputs are concentrated or diffuse.

### Adversarial stress-test
```bash
./p4lottery stress-test br/lotofacil                     # inject random draws, test Δ
```
*How it works:* It compares strategy scores on historical draws against randomly generated draws. Identical scores indicate no detectable lift over random noise.

### Unsupervised clustering
```bash
./p4lottery cluster br/lotofacil                         # K-Means draw profiles
```
*How it works:* It groups historical draws into structural profiles (such as high-sum or cluster-heavy) using K-Means clustering.

### Esoteric cycle correlation
```bash
./p4lottery detect-patterns br/lotofacil                 # lunar + solar overlay
```
*How it works:* It provides an exploratory overlay of lunar and solar cycle metrics onto historical draw outcomes.

### Regime-shift detection
```bash
./p4lottery compare-draws br/lotofacil                   # JS divergence vs history
```
*How it works:* It computes Jensen-Shannon divergence between recent and historical draw distributions. Large divergence values flag statistical regime shifts.

### Passive daily log
```bash
./p4lottery log br/lotofacil                    # append snapshot to data/draw_log.jsonl
```
*How it works:* It appends a daily diagnostic snapshot for each game. Over time, this log tracks strategy metrics and score stability.

### Explain flag (on suggest)
```bash
./p4lottery suggest br/lotofacil --explain          # show top-3 contributing numbers
./p4lottery suggest br/lotofacil --window-check     # abort if signal is unstable
```

---

## 🧘 Pro-Tip: The "Harmonious" Filter
The engine can automatically filter out statistically atypical tickets via **`--filters balanced`**:
- **Sum-Range Check:** Ensuring the total isn't too high or too low.
- **Parity Balance:** Discarding all-even or all-odd tickets.
- **Decade Breadth:** Ensuring the numbers are spread across the board.

---

## 📚 Appendix: Strategy Index

The engine supports a vast library of analytical and esoteric strategies. You can use these names with `--strategy <name>`.

### Statistical Tier (Nerd Mode)
- **`markov`**: First-order Markov chain transitions.
- **`bayesian`**: Recency-weighted Bayesian frequency.
- **`weighted`**: Balanced blend of frequency, gap, and position.
- **`hedge`**: Optimized for high-frequency lower-tier prize stability (Safe Play).
- **`vix_jitter`**: Correlates draw randomness with global financial volatility regimes.
- **`monte_carlo`**: Structural simulation and filtering.
- **`pattern`**: Empirical pattern matching.
- **`momentum`**: RSI-style frequency trend detection.
- **`spectral`**: FFT-based periodicity analysis.
- **`streak`**: Hot/Cold streak tracking.
- **`crowd_avoidance`**: Psychological bias evasion (EV focus).
- **`steiner_wheel`**: Combinatorial covering designs.
- **`void`**: Spatial void analysis for mean reversion.
- **`copairs`**: Co-occurrence and companion number analysis.
- **`cycle`**: Hit cycle and oscillation analysis.
- **`mutual_info`**: Information-theoretic dependency mapping.
- **`stability`**: Long-term hit rate variance tracking.
- **`harmonic`**: Convergence of physical grid and statistical lift.
- **`fisher`**: Information geometry and sensitivity peaks.
- **`primes`**: Prime density oscillator (Lunar-entrained).
- **`positional`**: Probability density of sorted draw slots.
- **`contagion`**: Physical grid neighbor 'spark' resonance.
- **`evt_extremes`**: Extreme Value Theory peaks.
- **`nash_equilibrium`**: Game-theoretic Nash equilibrium.
- **`hazard_weibull`**: Weibull survival model of the delay between hits. It scores numbers that are "due" under an aging or clustering pattern.
- **`stefan_mandel`**: 💼 Stefan Mandel Combinatorial Condensation — mathematical arbitrage formula targeting jackpots that exceed total combination costs with optimal coverage density.

### Esoteric & Chaos Tier (Absurdity Engine)
- **`numerology`**: Pythagorean date-based reduction.
- **`trevo_sorte`**: Lucky number from the birth day, a master table of days and weekdays, and single-draw or multi-draw (Teimosinha) horizons.
- **`iching`**: Yarrow stalk hexagram casting.
- **`kabbalistic`**: Sephirot numerology and Triangle of Life.
- **`ley_lines`**: Astro-cartography and Earth grid resonance.
- **`noosphere`**: Global entropy jitter and collective unconscious.
- **`sefirot`**: Kabbalistic Tree of Life emanation paths.
- **`solar`**: NOAA K-index solar flare correlation.
- **`moon_phase`**: Lunar cycle and tidal drag frequency.
- **`weather`**: Atmospheric condition and refraction correlation.
- **`fibonacci`**: Golden ratio and market retracement levels.
- **`zodiac`**: Western astrological sign resonance.
- **`biorhythm`**: Personal biological cycle harmonics.
- **`lorentz`**: Strange attractor and Butterfly Effect simulation.
- **`sentiment`**: Social pulse and digital viral simulation.
- **`reincarnation`**: Past-life draw signature matching.
- **`entropy_global`**: Global chaos peak correlation.
- **`gematria`**: Linguistic vibration and name mapping.
- **`refraction`**: Atmospheric static potential mapping.
- **`seismic`**: Seismic activity resonance from USGS earthquake data.
- **`archetypes`**: Numerical archetypes and balanced narrative.
- **`kinetic`**: Pseudo-kinetic bouncing balls simulation.
- **`benford_illusion`**: Benford's Law anomaly analysis.
- **`retrocausality`**: Quantum retrocausality and future echoes.
- **`sacred_manifold`**: Spherical grid alignment with celestial transits.
- **`tda_topology`**: Topological data analysis and structural holes.

### Advanced & ML Tier
- **`synapse`**: The "Universal Conjunction" — convergence of Statistical, Deep, and Chaos tiers (The Peak Strategy).
- **`regime`**: Dynamic switching between models based on detected statistical "market regimes".
- **`voting`**: Weighted average ensemble of multiple independent strategies.
- **`logistic`**: Logistic regression classifier for probability estimation.
- **`knn`**: K-Nearest Neighbors sequence similarity clustering.
- **`quantum_anneal`**: Simulated quantum tunneling for cold-escape.
- **`survival`**: Alpha-pruning meta-ensemble (Auto-Backtest).
- **`transformer`**: Attention-based deep sequence modeling.
- **`lstm_gru`**: Recurrent memory cell sequence modeling.
- **`cnn_1d`**: Dilated 1D convolutional signal motifs.
- **`prob_weighted`**: Precision-weighted adaptive ensemble.
- **`hybrid`**: Two-stage statistical-structural filter.
- **`stacking`**: Meta-learner strategy blending.
- **`gnn`**: Graph Convolutional Network — spatial propagation over the number-adjacency grid.

### Foundation Tier (Zero-Shot)
- **`timesfm`**: Google TimesFM 2.5 zero-shot forecast over each number's binary hit-indicator series — no per-game training. `pip install 'lottery-engine[foundation]'`.
- **`tabfm`**: TabPFN zero-shot in-context tabular classification over engineered per-number features (gap, rolling frequency, historical mean gap, parity, pool position). Same optional install as `timesfm`.

---

*Disclaimer: This project is a mathematical and esoteric exploration. Use for entertainment only. Luck favors the bold.*
