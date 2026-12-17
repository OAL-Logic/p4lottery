# Empirical Study: Bolão da Mega da Virada Opportunities vs. Cross-Draw Benchmarks

- **Date:** 2026-12-12
- **Jurisdiction:** `br` (Brazil — Caixa Econômica Federal)
- **Data Source:** Local DuckDB archive (`data/lottery.db`, read-only snapshot; 16,557 total draw records across 8 lotteries)
- **Games Covered:** Mega-Sena & Mega da Virada (`br/mega-sena`), Lotofácil & Lotofácil da Independência (`br/lotofacil`), Quina & Quina de São João (`br/quina`), Dupla Sena (`br/dupla-sena`), and +Milionária (`br/mais-milionaria`)
- **Privacy Compliance:** Zero Personal Identifiable Information (PII); aggregate public draw statistics and synthetic structure examples only (`python3 scripts/check_no_pii.py` compliant)
- **Canonical CLI:** `./p4lottery bolao {capture,rank,benchmark,devtools}`

---

## Executive Summary & Scientific Honesty Statement

This study evaluates **Bolão da Mega da Virada** opportunities using exact combinatorics, hypergeometric probability, Poisson prize-sharing models, and empirical draw records from `data/lottery.db`. It separates claims into three strict categories:

1. **Mathematical properties:** Exact identities from combinatorics and probability theory (such as $C(n, 6)$ combination counts, hypergeometric hit probabilities, cascade multipliers, linearity of expectation, and fee-drag formulas).
2. **Empirical results:** Direct measurements computed from historical Caixa records in `data/lottery.db` (including all $N = 17$ Mega da Virada editions from Draw 1140 to Draw 2955, the last $N = 200$ regular Mega-Sena draws with payout payloads, and $N = 785$ regular Mega-Sena draws from 2020–2026 for crowding correlations).
3. **Heuristics:** Practical selection criteria for ranking available bolões (such as anti-crowding filters and budget-constrained variance targeting).

> **Core Mathematical Reality (No Free Lunch):**
> A bolão **never** increases expected value (EV) per real relative to a zero-fee direct bet. By linearity of expectation, a multiple bet of $n$ numbers has the exact same gross expected return per base combination as buying $C(n, 6)$ single 6-number bets. Any retailer service fee ($f > 0$, up to Caixa's 35% online cap) strictly reduces EV by the fee drag $\frac{f}{1+f}$. At the 35% cap, **25.9%** of every real spent is lost immediately to the fee (efficiency = `0.7407`).

Within those mathematical bounds, an empirically sound **Bolão da Mega da Virada opportunity** is defined by five concrete, verifiable criteria—not by "hot numbers" or superstition:

1. **Minimal service fee ($f \ll 35\%$):** Hunting low-fee bolões (efficiency closer to `1.000`) is the largest direct, guaranteed financial gain available in the bolão marketplace.
2. **Zero duplicate combinations:** Ensuring multi-bet bolões (such as `10×7`) contain $100\%$ distinct 6-number subsets so budget is not wasted on overlapping combinations.
3. **Accessible high-$n$ variance smoothing:** Gaining exposure to high-$n$ multiple bets (for example, `1×15` with $P(\text{any prize} \ge 4) = 2.979\%$ vs. $0.0435\%$ for a single bet) at a quota price of R$ 300–405 instead of the R$ 30,030 solo ticket cost.
4. **Anti-crowding number selection:** Avoiding birthday/calendar clustering ($\le 31$) and arithmetic patterns to reduce pari-mutuel prize splitting when Mega da Virada volume reaches 400M–509M combinations. In `data/lottery.db`, drawn counts of numbers $\le 31$ correlate strongly with higher winner crowding in both Mega da Virada ($N = 17$, Spearman $\rho = +0.740, p = 0.0007$) and regular Mega-Sena ($N = 785$, $\rho = +0.569, p = 2.05 \times 10^{-68}$).
5. **Realistic EV expectations:** Even on Mega da Virada's record R$ 1.091 billion Sena pool (Draw 2955, 2026-01-01), massive ticket sales (508.7M combinations, $\lambda \approx 10.16$ expected winners) kept uniform-random EV strongly negative (`-61.4%` at 0% fee; `-71.4%` at 35% fee). Positive or near-breakeven EV occurs only when an accumulated jackpot is exceptionally large relative to sales volume, crowding is low, and fee drag is minimal.

---

## 1. Data Scope & Methodology

All empirical numbers in this report come from read-only queries against `data/lottery.db`. Table 1 documents exact table coverage so sample sizes ($N$) and payload boundaries remain transparent.

| Lottery ID | Game | Total Draws ($N$) | Draw ID Range | Date Range | Full Payout JSON (`premiacoes`, `valorArrecadado`) |
| --- | --- | ---: | --- | --- | ---: |
| `br/mega-sena` | Mega-Sena (+ Virada) | 3,097 | 1 – 3097 | 1996-03-11 to 2026-12-10 | 3,012 draws (Draws 1–3012, up to 2026-05-28) |
| `br/lotofacil` | Lotofácil | 3,852 | 1 – 3852 | 2003-09-29 to 2026-12-11 | Numbers & dates only (0 payout payloads) |
| `br/quina` | Quina | 7,184 | 1 – 7184 | 1994-03-13 to 2026-12-11 | Numbers & dates only (0 payout payloads) |
| `br/dupla-sena` | Dupla Sena | 86 | 2958 – 3043 | 2026-05-18 to 2026-12-11 | Numbers & dates only (0 payout payloads) |
| `br/mais-milionaria` | +Milionária | 60 | 356 – 415 | 2026-05-20 to 2026-12-11 | Numbers & dates only (0 payout payloads) |

**Scope Note:** Historical revenue, winner counts, and pari-mutuel tier payouts are analyzed empirically on `br/mega-sena` (where 3,012 complete Caixa JSON payloads exist in `data/lottery.db`). Cross-game comparisons with Lotofácil, Quina, Dupla Sena, and +Milionária combine observed DuckDB draw archives (numbers, dates, and special-edition dates) with exact combinatorics and official Caixa base ticket prices from `data/pricing_and_multiple_bets.yaml` (effective 2025-07-09).

### Official Mega-Sena Base Ticket Price Schedule Used for Volume Estimates

To estimate base 6-number combinations sold ($\hat{M} = \text{valorArrecadado} / c_{\text{base}}$) across eras without distortion, each Mega-Sena draw uses the official Caixa single-bet price active on its draw date:

- **2009-09 to 2014-05-10:** R$ 2.00
- **2014-05-11 to 2015-05-23:** R$ 2.50
- **2015-05-24 to 2019-11-10:** R$ 3.50
- **2019-11-11 to 2023-04-29:** R$ 4.50
- **2023-04-30 to 2025-07-08:** R$ 5.00
- **2025-07-09 onward:** R$ 6.00

---

## 2. Mega da Virada Historical Profile ($N = 17$, 2009–2025/26)

Mega da Virada launched on **2009-12-31 (Draw 1140)** as Caixa's non-accumulating New Year's special edition. (Earlier December 31 draws in `data/lottery.db`—Draws 148, 200, 725, 829, 931, and 1035—were regular accumulating draws, four of which rolled over with zero Sena winners.) From 2009 through the 2025/26 edition (**Draw 2955**, drawn on `2026-01-01`), DuckDB records all **$N = 17$ official Mega da Virada editions**. Note that Caixa's API only began setting `concursoEspecial: true` in the payload from Draw 2000 (2017) onward; including Draws 1140–1890 captures the full 17-edition series.

### 2.1 Edition-by-Edition Empirical Record (`data/lottery.db`)

| Draw | Date | Base Price | Revenue (`valorArrecadado`) | Est. Combos ($\hat{M}$) | Sena Pool ($g_6 \times v_6$) | Sena % of Paid | $g_6$ Winners | Quina ($v_5$) | Quadra ($v_4$) | Total Paid / Rev | Drawn $\le 31$ |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| 1140 | 2009-12-31 | R$ 2.00 | R$ 435.3M | 217.7M | R$ 144.9M | 70.1% | 2 | R$ 34,724.23 | R$ 650.33 | 47.5% | 2/6 |
| 1245 | 2010-12-31 | R$ 2.00 | R$ 472.5M | 236.3M | R$ 194.4M | 74.3% | 4 | R$ 17,722.09 | R$ 416.34 | 55.4% | 2/6 |
| 1350 | 2011-12-31 | R$ 2.00 | R$ 549.3M | 274.7M | R$ 177.6M | 69.5% | 5 | R$ 33,711.30 | R$ 536.83 | 46.6% | 3/6 |
| 1455 | 2012-12-31 | R$ 2.00 | R$ 640.5M | 320.3M | R$ 244.8M | 72.9% | 3 | R$ 27,413.18 | R$ 473.01 | 52.4% | 1/6 |
| 1560 | 2013-12-31 | R$ 2.00 | R$ 758.2M | 379.1M | R$ 224.7M | 67.6% | 4 | R$ 38,701.20 | R$ 701.67 | 43.9% | 2/6 |
| 1665 | 2014-12-31 | R$ 2.50 | R$ 871.3M | 348.5M | R$ 263.3M | 68.0% | 4 | R$ 19,764.32 | R$ 432.36 | 44.4% | 5/6 |
| 1775 | 2015-12-31 | R$ 3.50 | R$ 620.3M | 177.2M | R$ 246.5M | 73.7% | 6 | R$ 43,913.49 | R$ 826.55 | 54.0% | 3/6 |
| 1890 | 2016-12-31 | R$ 3.50 | R$ 735.9M | 210.2M | R$ 220.9M | 68.2% | 6 | R$ 25,481.21 | R$ 485.30 | 44.0% | 4/6 |
| 2000 | 2017-12-31 | R$ 3.50 | R$ 890.9M | 254.6M | R$ 306.7M | 71.1% | 17 | R$ 10,565.03 | R$ 423.12 | 48.4% | 4/6 |
| 2110 | 2018-12-31 | R$ 3.50 | R$ 886.0M | 253.2M | R$ 302.5M | 70.9% | 52 | R$ 6,644.73 | R$ 240.17 | 48.1% | 5/6 |
| 2220 | 2019-12-31 | R$ 4.50 | R$ 1,028.9M | 228.6M | R$ 304.2M | 67.9% | 4 | R$ 57,537.06 | R$ 1,099.78 | 43.6% | 1/6 |
| 2330 | 2020-12-31 | R$ 4.50 | R$ 1,175.7M | 261.3M | R$ 325.3M | 66.4% | 2 | R$ 48,978.81 | R$ 919.27 | 41.7% | 3/6 |
| 2440 | 2021-12-31 | R$ 4.50 | R$ 1,510.3M | 335.6M | R$ 378.1M | 64.1% | 2 | R$ 50,861.33 | R$ 866.88 | 39.0% | 3/6 |
| 2550 | 2022-12-31 | R$ 4.50 | R$ 1,958.4M | 435.2M | R$ 542.0M | 66.4% | 5 | R$ 45,438.78 | R$ 877.04 | 41.7% | 3/6 |
| 2670 | 2023-12-31 | R$ 5.00 | R$ 2,426.3M | 485.3M | R$ 588.9M | 63.4% | 5 | R$ 70,083.58 | R$ 1,215.71 | 38.3% | 2/6 |
| 2810 | 2024-12-31 | R$ 5.00 | R$ 2,490.3M | 498.1M | R$ 635.5M | 64.3% | 8 | R$ 65,895.79 | R$ 1,086.04 | 39.7% | 4/6 |
| 2955 | 2026-01-01 | R$ 6.00 | R$ 3,052.4M | 508.7M | R$ 1,091.4M | 90.6% | 6 | R$ 11,931.42 | R$ 216.76 | 39.5% | 3/6 |

### 2.2 Key Aggregate Findings ($N = 17$)

- **Zero solo winners (100% split rate):** Across all 17 editions, **0 of 17** produced a solo Sena winner (`g6 == 1`), and **17 of 17** split the top prize among at least 2 winning bets (min `2`, median `5`, mean `7.94`, max `52` in Draw 2110).
- **Scale and payouts (all 17 editions):**
  - Revenue: min R$ 435.3M, median R$ 886.0M, mean R$ 1,206.0M, max R$ 3,052.4M.
  - Sena pool: min R$ 144.9M, median R$ 302.5M, mean R$ 364.2M, max R$ 1,091.4M.
  - Quina ($v_5$): min R$ 6,644.73, median R$ 34,724.23, mean R$ 35,845.15, max R$ 70,083.58.
  - Quadra ($v_4$): min R$ 216.76, median R$ 650.33, mean R$ 674.54, max R$ 1,215.71.
- **Recent 5-edition regime (Draws 2440–2955, 2021–2025/26):** Median volume jumped to **485.3M combinations** (mean 452.6M) and median Sena pool reached **R$ 588.9M** (mean R$ 647.2M), while total realized payout-to-revenue ratio compressed to **38.3%–41.7%**.
- **2025/26 Prize-Split Regime Shift (Draw 2955):** In Draw 2955, the Sena pool absorbed **90.6%** of all distributed prize money (R$ 1,091.4M out of R$ 1,205.0M total paid), compared to **63.4%–74.3%** across 2009–2024. That reallocation pushed the Sena pool past R$ 1 billion while cutting lower-tier payouts sharply: Quina fell to **R$ 11,931.42** (down 81.9% from 2024's R$ 65,895.79) and Quadra fell to **R$ 216.76** (down 80.0% from 2024's R$ 1,086.04). For high-$n$ bolões, lower-tier cascade payouts therefore recover much less of the ticket cost under the 90/5/5 split than under the historical 62/19/19 split.
- **Uniformity Verification (Refuting "Hot Virada Numbers"):** Testing all 102 balls drawn across the $N = 17$ Mega da Virada editions against a discrete uniform distribution over $\{1, \dots, 60\}$ yields $\chi^2 = 45.06$ ($\text{df} = 59$, $p = 0.9096$). Although numbers `10` and `33` appeared 5 times each and 8 numbers have not yet appeared, the distribution is fully consistent with fair random sampling. Selecting publicized "most frequent Virada numbers" provides no hit-rate benefit and risks increasing pari-mutuel crowding.

### 2.3 How Non-Accumulation Changes Expected Payout per Combination

In regular Mega-Sena draws, `85.5%` of draws roll over (`acumulou = true`), so the Sena pool is frequently withheld and carried forward. In Mega da Virada, 100% of the accumulated annual special reserve plus the draw's prize allocation is guaranteed to pay out on draw night (cascading to Quina if zero 6-hit tickets occur, though at $\hat{M} \approx 500\text{M}$ combinations, $P(g_6 = 0) = e^{-10} \approx 0.0045\%$).

However, **non-accumulation does not guarantee higher EV per real**:

- Because Mega da Virada revenue surges to R$ 2.5B–3.05B (~500M combinations), the year-long accumulated reserve is diluted across ~500M entries.
- Realized total prize payouts divided by gross revenue (`Total Paid / Revenue`) across all 17 editions ranged from **38.3% to 55.4%** (median **44.0%**, mean **45.2%**)—and settled at **38.3%–39.7%** in 2023–2025/26.

---

## 3. Cross-Draw & Cross-Game Empirical Comparison

To place Bolão da Mega da Virada in context, Table 2 compares it directly against **Regular Mega-Sena**, **Special Mid-Year Mega-Sena (Draw 3010)**, and four other Caixa games recorded in `data/lottery.db`.

### 3.1 Mega da Virada vs. Regular Mega-Sena & Special Rollover Draws (`data/lottery.db`)

| Draw Cohort (DuckDB `br/mega-sena`) | Sample ($N$) | Rollover Rate | Solo Share When Won | Est. Combos (Median) | Sena Pool When Won (Median) | Quina $v_5$ (Median) | Quadra $v_4$ (Median) | Uniform EV/R$ (0% Fee) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Mega da Virada (All, 2009–2025/26)** | 17 | 0.0% | 0.0% (0/17) | 274.7M | R$ 302.5M | R$ 34,724.23 | R$ 650.33 | 0.440 (med. paid/rev) |
| **Mega da Virada 2025/26 (Draw 2955)** | 1 | 0.0% | Split (6) | 508.7M | R$ 1,091.4M | R$ 11,931.42 | R$ 216.76 | 0.386 (R$ 2.32 / R$ 6) |
| **Mega da Virada 2024 (Draw 2810)** | 1 | 0.0% | Split (8) | 498.1M | R$ 635.5M | R$ 65,895.79 | R$ 1,086.04 | 0.434 (R$ 2.17 / R$ 5) |
| **Special Mega-Sena (Draw 3010, 2026-05-24)** | 1 | 0.0% | Split (2) | 89.1M | R$ 336.3M | R$ 13,890.02 | R$ 311.65 | **0.560** (R$ 3.36 / R$ 6) |
| **Big Regular Rollover (Draw 2979, 2026-03-03)** | 1 | Won | **Solo (1)** | 20.7M | R$ 158.0M | R$ 38,728.95 | R$ 1,034.09 | **0.546** (R$ 3.28 / R$ 6) |
| **Regular Mega-Sena (Last 200, Draws 2811–3012)** | 200 | 85.5% | **89.7% (26/29)** | 9.13M | R$ 52.0M | R$ 47,783.88 | R$ 995.90 | 0.233 (mean realized) |
| **Regular Mega-Sena (R$ 6 Era, Draws 2886–3012)** | 125 | 87.2% | 87.5% (14/16) | 9.09M | R$ 71.9M | R$ 45,167.65 | R$ 1,007.29 | — |

**Critical Empirical Insight:**
Compare **Draw 2979** (a deeply rolled-over regular Mega-Sena draw on `2026-03-03`: Sena pool R$ 158.04M, revenue R$ 124.4M = 20.7M combos, $\lambda = 0.41$, expected solo share $81.9\%$) against **Draw 2955** (Mega da Virada 2025/26: Sena pool R$ 1,091.4M, 508.7M combos, $\lambda = 10.16$, expected solo share $9.8\%$). Under uniform number selection at 0% fee:
- Draw 2979 delivered **R$ 3.28 EV per R$ 6.00 bet (`-45.4%` ROI)**.
- Draw 3010 (a mid-year `concursoEspecial: true` draw on `2026-05-24` with R$ 336.3M pool and 89.1M combos) delivered **R$ 3.36 EV per R$ 6.00 bet (`-44.0%` ROI)**.
- Draw 2955 delivered **R$ 2.32 EV per R$ 6.00 bet (`-61.4%` ROI)**—falling to **`-71.4%` ROI** at a 35% bolão fee.

Headline jackpot size alone is misleading because Virada volume increases roughly $25\times$ faster than a large regular rollover, driving prize-splitting down to ~10% expected solo share unless the ticket actively mitigates crowding.

### 3.2 Cross-Game Structural Benchmark (Exact Combinatorics + DuckDB Archives)

| Game (`lottery_id`) | Rules & Archetype | Base Price | Exact Top-Tier Odds | Single-Bet $P(\text{any prize})$ | Typical Multiple-Bet Bolão Example | Annual Non-Accumulating Special (DuckDB Examples) | Key Bolão Dynamics |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| **Mega-Sena** (`br/mega-sena`, $N=3,097$) | 6 from 60 (sparse single-pool) | R$ 6.00 | 1 in 50,063,860 | 0.0435% (1 in 2,298) | `1×15` (5,005 combos, R$ 30,030): $P(\text{any}) = 2.979\%$ | **Mega da Virada** (Draws 1140–2955) | Highest bolão liquidity & jackpot headline; extreme prize splitting ($\lambda \approx 10$); strong birthday-crowding sensitivity. |
| **Lotofácil** (`br/lotofacil`, $N=3,852$) | 15 from 25 (high-density single-pool) | R$ 3.50 | 1 in 3,268,760 | **10.589%** (1 in 9.44) | `1×18` (816 combos, R$ 2,856): $P(\text{any}) = \mathbf{60.137\%}$, $P(15) = 1\text{ in }4,006$ | **Lotofácil da Independência** (e.g., Draws 2610, 2900, 3190, 3480) | Fixed lower tiers (11/12/13 hits) act as a predictable cash rebate; massive cascade returns on `1×17`–`1×20` bolões; no birthday bias (`max=25`). |
| **Quina** (`br/quina`, $N=7,184$) | 5 from 80 (ultra-sparse single-pool) | R$ 3.00 | 1 in 24,040,016 | 2.926% (1 in 34.18) | `1×10` (252 combos, R$ 756): $P(\text{any}) = 11.514\%$, $P(5) = 1\text{ in }95,397$ | **Quina de São João** (e.g., Draws 5881, 6172, 6462, 6760, 7051) | Lower-tier Duque (2 hits) and Terno (3 hits) yield frequent small cascades; pool 1–80 allows even stronger anti-crowding above 31 (`61.25%` of pool $> 31$). |
| **Dupla Sena** (`br/dupla-sena`, $N=86$) | 6 from 50, **2 independent draws/ticket** | R$ 3.00 | 1 in 7,945,350 (either draw) | 3.485% (1 in 28.70, either draw) | `1×10` (210 combos, R$ 630): two independent chances at 3–6 hits | **Dupla de Páscoa** (Easter special) | Dual-draw structure doubles top-tier hit rate per ticket relative to single 6/50 ($C(50,6)=15,890,700$); lower unit cost (R$ 3.00). |
| **+Milionária** (`br/mais-milionaria`, $N=60$) | 6 from 50 + **2 from 6 trevos** (multi-pool) | R$ 6.00 | 1 in 238,360,500 | **8.780%** (1 in 11.39 across 10 tiers) | Multiple bets expand main numbers (up to 12) and/or trevos (up to 6) | Persistent multi-draw rollovers (rare top hits) | 10-tier payout ladder gives frequent small hits (2+1 trevo pays fixed tier), but extreme 1-in-238.4M jackpot odds mean top-tier equity is heavily diluted in bolões. |

**Cross-Game Takeaway for Bolão Buyers:**
- If the goal is **high hit frequency and frequent cash rebates**, a `1×18` **Lotofácil** bolão ($P(\text{any}) = 60.14\%$, $P(\text{top}) = 1\text{ in }4,006$) dominates Mega da Virada (`1×15`: $P(\text{any}) = 2.98\%$, $P(\text{top}) = 1\text{ in }10,003$) at less than one-tenth of the total face value (R$ 2,856 vs. R$ 30,030), and suffers zero birthday bias because all numbers are $\le 25$.
- If the goal is **asymmetric tail-jackpot exposure** with moderate entry cost, **Mega da Virada** provides deep retailer inventory for `1×10` to `1×15` tickets, while **Quina de São João** offers a cheaper sparse alternative (R$ 3.00 base, 1-in-24.0M top odds, wide non-birthday range `32–80`).

---

## 4. Bolão Structure, Cascade Multipliers & Fee-Drag Economics

### 4.1 Exact Mega da Virada Structure Comparison (Base Price = R$ 6.00)

For a single multiple bet of $n$ numbers in Mega-Sena (6/60), the probability of matching exactly $h$ of the 6 drawn numbers follows the exact hypergeometric distribution:

$$P(H = h) = \frac{\binom{n}{h}\binom{60-n}{6-h}}{\binom{60}{6}}$$

When a single $n$-number bet matches $h \in \{4, 5, 6\}$ drawn numbers, its embedded 6-number subsets trigger exact **cascade multipliers**:
- **$h = 4$ hits:** $\binom{n-4}{2}$ Quadras.
- **$h = 5$ hits:** $(n-5)$ Quinas + $5\binom{n-5}{2}$ Quadras.
- **$h = 6$ hits:** $1$ Sena + $6(n-6)$ Quinas + $15\binom{n-6}{2}$ Quadras.

| Structure | Combos $C(n,6)$ | Face Value (0% Fee) | Typical Quotas | Exact $P(\text{Sena})$ | $P(\text{Any Prize} \ge 4)$ | Cascade at 4 Hits | Cascade at 5 Hits | Cascade at 6 Hits |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| `1×6` (single baseline) | 1 | R$ 6.00 | 1 | 1 in 50,063,860 | 0.0435% (1 in 2,298) | 1 Quadra | 1 Quina | 1 Sena |
| **`1×8`** | 28 | R$ 168.00 | 10 | 1 in 1,787,995 | 0.191% (1 in 523) | 6 Quadras | 3 Quinas + 15 Quadras | 1 Sena + 12 Quinas + 15 Quadras |
| **`10×7` (disjoint)** | 70 | R$ 420.00 | 20 | 1 in 715,198 | 0.981%* (1 in 102) | 3 Quadras (per hit bet) | 2 Quinas + 5 Quadras | 1 Sena + 6 Quinas |
| **`1×10`** | 210 | R$ 1,260.00 | 25 | 1 in 238,399 | 0.539% (1 in 185) | 15 Quadras | 5 Quinas + 50 Quadras | 1 Sena + 24 Quinas + 90 Quadras |
| **`1×12`** | 924 | R$ 5,544.00 | 50 | 1 in 54,182 | 1.193% (1 in 83.8) | 28 Quadras | 7 Quinas + 105 Quadras | 1 Sena + 36 Quinas + 225 Quadras |
| **`1×15`** | 5,005 | R$ 30,030.00 | 100 | 1 in 10,003 | **2.979%** (1 in 33.6) | **55 Quadras** | **10 Quinas + 225 Quadras** | **1 Sena + 54 Quinas + 540 Quadras** |
| `1×20` (Caixa max) | 38,760 | R$ 232,560.00 | 100 | 1 in 1,292 | 8.865% (1 in 11.3) | 120 Quadras | 15 Quinas + 525 Quadras | 1 Sena + 84 Quinas + 1,365 Quadras |

*\*Note on `10×7`: $P(\text{Sena}) = 70 / 50,063,860$ is exact when all 70 six-number subsets are disjoint. $P(\text{any} \ge 4) \approx 1 - (1 - P_{\text{1×7}}(\text{any}))^{10} = 0.981\%$ assumes 10 independent 7-number tickets.*

**Variance vs. Expectation Check (Mathematical Identity):**
Notice that `10×7` (70 combinations) achieves a higher `P(any prize)` (`0.981%`) than `1×10` (`0.539%`), despite `1×10` containing **3× as many combinations** (`210` vs. `70`). That happens because `1×10` packs all 210 combinations onto 10 shared numbers, trading fewer winning draws for larger cascade bursts (`15 Quadras` when hitting 4 numbers vs. `3 Quadras`). By exact linearity of expectation, for every tier $t \in \{4, 5, 6\}$:

$$\mathbb{E}[\text{Tier-}t \text{ prizes in } 1\times n] = \binom{n}{6} \cdot P_{\text{1×6}}(H = t)$$

Multiple bets reshape the **variance and hit-frequency distribution**—they never create excess EV.

**Impact of the 2025/26 Payout Split on `1×15` Cascades:**
- Under Draw 2810's 2024 payouts (Quina R$ 65,895.79, Quadra R$ 1,086.04), a `1×15` bolão (100 quotas) hitting **4 numbers** won `55 Quadras` = **R$ 59,732** (`R$ 597.32/quota`, returning `1.47×–1.99×` a quota price); hitting **5 numbers** won `10 Quinas + 225 Quadras` = **R$ 903,317** (`R$ 9,033/quota`).
- Under Draw 2955's 2025/26 payouts (Quina R$ 11,931.42, Quadra R$ 216.76), the exact same **4-hit** cascade pays **R$ 11,922** (`R$ 119.22/quota`, recovering only `29%–40%` of a quota), and a **5-hit** cascade pays **R$ 168,085** (`R$ 1,681/quota`). Lower-tier consolation value shrank by roughly **80%** under the 90/5/5 regime.

### 4.2 Fee Economics & Efficiency Table (0%, 10%, 20%, and 35% Cap)

Caixa allows lotéricas to charge a service fee $f \in [0\%, 35\%]$ on bolão quotas sold online (`loteriasonline.caixa.gov.br`). Define:

$$\text{Efficiency} = \frac{1}{1 + f}, \qquad \text{Fee Drag} = \frac{f}{1 + f}, \qquad c_{\text{eff}} = 6.00 \times (1 + f)$$

| Service Fee ($f$) | Efficiency ($\frac{1}{1+f}$) | Fee Drag ($\frac{f}{1+f}$) | Eff. Cost / Combo | `1×8` (10q) | `10×7` (20q) | `1×10` (25q) | `1×12` (50q) | `1×15` (100q) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **0%** (Direct / Friends) | **1.0000** (100.0%) | **0.0%** | R$ 6.00 | R$ 16.80 | R$ 21.00 | R$ 50.40 | R$ 110.88 | R$ 300.30 |
| **10%** (Low-Fee Lotérica) | **0.9091** (90.9%) | **9.1%** | R$ 6.60 | R$ 18.48 | R$ 23.10 | R$ 55.44 | R$ 121.97 | R$ 330.33 |
| **20%** (Mid-Fee Lotérica) | **0.8333** (83.3%) | **16.7%** | R$ 7.20 | R$ 20.16 | R$ 25.20 | R$ 60.48 | R$ 133.06 | R$ 360.36 |
| **35%** (Online Cap) | **0.7407** (74.1%) | **25.9%** | R$ 8.10 | R$ 22.68 | R$ 28.35 | R$ 68.04 | R$ 149.69 | R$ 405.40 |

**Marketplace Reality:** Online Caixa bolão listings frequently cluster at the maximum **35% service fee** (`efficiency = 0.7407`). Moving from a 35%-fee bolão to a 10%-fee bolão increases real purchasing power per real by **+22.7%** (`0.9091 / 0.7407 = 1.227`) with zero statistical uncertainty.

### 4.3 Hidden Cost: Duplicate-Combination Overlap in Multi-Bet Bolões

Single-bet bolões (`1×8`, `1×10`, `1×12`, `1×15`) guarantee **100% unique** 6-number subsets by construction. Multi-bet bolões (`10×7`, `10×8`, `10×6`) do **not**: if two 7-number tickets share 6 numbers, both contain the identical 6-number combination.

| `10×7` Bolão (70 Nominal Combos, Face R$ 420) | Unique 6-Combos | Unique Coverage Ratio | Eff. Cost / Unique Combo (0% Fee) | Eff. Cost / Unique Combo (35% Fee) |
| --- | ---: | ---: | ---: | ---: |
| Zero duplicates (optimal) | 70 / 70 | 100.0% | R$ 6.00 | R$ 8.10 |
| 5 duplicate combos | 65 / 70 | 92.9% | R$ 6.46 | R$ 8.72 |
| 10 duplicate combos | 60 / 70 | 85.7% | R$ 7.00 | R$ 9.45 |
| 20 duplicate combos | 50 / 70 | 71.4% | R$ 8.40 | R$ 11.34 |

A 35%-fee `10×7` bolão with 20 duplicate combinations pushes the effective cost per unique 6-number combination to **R$ 11.34** (+89% above face value!). Auditing unique combination coverage before purchasing multi-bet bolões prevents silent efficiency loss.

---

## 5. Empirical Anti-Crowding Proof & Prize-Sharing Sensitivity

### 5.1 Direct Empirical Proof of Birthday Bias in `data/lottery.db`

Because Mega-Sena numbers span `1–60`, human players disproportionately select calendar dates (`1–31`) and visually structured patterns. We test this directly in `data/lottery.db` by comparing the count of drawn numbers $\le 31$ (`bday_count`) against the **crowding ratio** $g_t / \mathbb{E}[g_t]$ (observed winners divided by the uniform expectation $\hat{M} \cdot P(H = t)$):

- **Mega da Virada ($N = 17$, 2009–2025/26):**
  - `bday_count` vs. Quadra crowding ratio ($g_4 / \mathbb{E}[g_4]$): **Spearman $\rho = +0.740$, $p = 0.0007$**
  - `bday_count` vs. Quina crowding ratio ($g_5 / \mathbb{E}[g_5]$): **Spearman $\rho = +0.663$, $p = 0.0037$**
  - `bday_count` vs. Sena winner count ($g_6$): **Spearman $\rho = +0.590$, $p = 0.0126$**
  - Extreme real example: **Draw 2110 (2018-12-31)** drew `[05, 10, 12, 18, 25, 33]` (5 of 6 numbers $\le 31$, several multiples of 5), yielding **$g_6 = 52$ Sena winners** (vs. ~5.1 expected), $g_4 / \mathbb{E}[g_4] = 2.80\times$, Quina = R$ 6,644.73, and Quadra = R$ 240.17. Contrast **Draw 2220 (2019-12-31)** (`[03, 35, 38, 40, 57, 58]`, only 1 of 6 $\le 31$): **$g_6 = 4$**, $g_4 / \mathbb{E}[g_4] = 0.79\times$, Quina = R$ 57,537.06, and Quadra = R$ 1,099.78.
- **Regular Mega-Sena 2020–2026 ($N = 785$ non-special draws):**
  - `bday_count` vs. Quadra crowding ratio: **Spearman $\rho = +0.569$, $p = 2.05 \times 10^{-68}$**
  - `bday_count` vs. Quina crowding ratio: **Spearman $\rho = +0.469$, $p = 3.79 \times 10^{-44}$**

| Drawn Numbers $\le 31$ (Regular Mega-Sena 2020–2026, $N=785$) | Sample ($n$) | Mean Quadra Crowding ($g_4 / \mathbb{E}[g_4]$) | Mean Quina Crowding ($g_5 / \mathbb{E}[g_5]$) | Median Quadra Payout ($v_4$) |
| :---: | ---: | ---: | ---: | ---: |
| **0 / 6** | 5 | 0.650× | 0.940× | **R$ 1,418.82** |
| **1 / 6** | 63 | 0.760× | 0.750× | **R$ 1,266.57** |
| **2 / 6** | 191 | 0.836× | 0.787× | R$ 1,102.51 |
| **3 / 6** | 269 | 0.962× | 0.950× | R$ 965.34 |
| **4 / 6** | 179 | 1.098× | 1.272× | R$ 866.28 |
| **5 / 6** | 63 | 1.363× | 1.404× | R$ 745.02 |
| **6 / 6** | 15 | **1.673×** | **2.030×** | **R$ 587.93** |

Drawn sets with `0/6` birthday numbers pay **2.41× more per Quadra** (R$ 1,418.82 vs. R$ 587.93) than draws with `6/6` birthday numbers—solely because fewer competing tickets share the pari-mutuel pool.

### 5.2 Poisson Solo-Share Model at Mega da Virada Volume ($\hat{M} = 400\text{M}\text{–}500\text{M}$)

Conditioned on holding a winning combination, let $K \sim \text{Poisson}(\lambda)$ be the number of competing winning tickets, where $\lambda = c_{\text{crowd}} \cdot \hat{M} / \binom{60}{6}$. The expected share of the Sena pool kept by one winning ticket is:

$$\mathbb{E}\left[\frac{1}{1 + K}\right] = \frac{1 - e^{-\lambda}}{\lambda}$$

| Crowd Density Profile ($c_{\text{crowd}}$) | $\hat{M}=400\text{M}$: $\lambda$ | $\hat{M}=400\text{M}$: $\mathbb{E}[\frac{1}{1+K}]$ | $\hat{M}=500\text{M}$: $\lambda$ | $\hat{M}=500\text{M}$: $\mathbb{E}[\frac{1}{1+K}]$ | Relative Payout vs. Uniform | Sena EV/Combo @ R$ 1.0B ($\hat{M}=500\text{M}$) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Anti-crowded (0–1 $\le 31$, $0.50\times$)** | 3.99 | **24.57%** | 4.99 | **19.89%** | **1.99×** | **R$ 3.97** |
| Below-average crowding ($0.75\times$) | 5.99 | 16.65% | 7.49 | 13.34% | 1.33× | R$ 2.67 |
| **Uniform random ($1.00\times$)** | 7.99 | 12.51% | 9.99 | 10.01% | 1.00× | R$ 2.00 |
| Mild birthday bias ($1.50\times$) | 11.98 | 8.34% | 14.98 | 6.68% | 0.67× | R$ 1.33 |
| **Heavy birthday bias ($2.50\times$)** | 19.97 | **5.01%** | 24.97 | **4.01%** | **0.40×** | **R$ 0.80** |

At Mega da Virada volume ($\hat{M} = 500\text{M}$), choosing an anti-crowded combination (`0.50×` density) roughly **doubles** expected Sena payout compared to uniform selection—and yields **~5×** the expected payout of a heavily birthday-clustered combination (`2.50×`), without changing hit probability by a single basis point.

### 5.3 Breakeven Sena Pool Thresholds ($\hat{M} = 500\text{M}$, Base Price = R$ 6.00)

Solving $\frac{1}{\binom{60}{6}} \cdot J \cdot \mathbb{E}\left[\frac{1}{1+K}\right] + \text{EV}_{\text{lower}} = 6.00 (1 + f)$ shows how large the Sena pool $J$ must be to reach breakeven ($\text{EV} = 0$) at 500M combinations:

| Payout Regime & Crowd Profile | Lower-Tier EV/Combo | Breakeven $J$ (0% Fee) | Breakeven $J$ (10% Fee) | Breakeven $J$ (35% Fee) | ROI at Draw 2955 ($J=\text{R\$ 1.09B}$, 0% Fee) | ROI at Draw 2955 (35% Fee) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **2025/26 Split (90/5/5), Uniform ($1.0\times$)** | R$ 0.17 | R$ 2.92B | R$ 3.22B | R$ 3.97B | -60.8% | -71.0% |
| **2025/26 Split (90/5/5), Anti-crowded ($0.5\times$)** | R$ 0.17 | **R$ 1.47B** | R$ 1.62B | R$ 2.00B | -24.9% | -44.4% |
| **2024 Split (62/19/19), Uniform ($1.0\times$)** | R$ 0.89 | R$ 2.55B | R$ 2.85B | R$ 3.60B | -48.8% | -62.0% |
| **2024 Split (62/19/19), Anti-crowded ($0.5\times$)** | R$ 0.89 | **R$ 1.29B** | R$ 1.44B | R$ 1.81B | -12.9% | -35.5% |

**Model Validation Check:** Under the 2025/26 split with uniform selection at 0% fee, the theoretical Poisson model predicts a total payout of **R$ 2.35 / R$ 6.00 = 39.2%** of revenue at Draw 2955—matching Draw 2955's actual observed `Total Paid / Revenue` of **39.5%** within 0.3 percentage points.

---

## 6. Practical Selection Framework (`./p4lottery bolao`)

For players who choose to participate in Bolão da Mega da Virada within a strict entertainment budget, the evidence points to a clear, disciplined ranking hierarchy implemented in `./p4lottery bolao`:

1. **Maximize fee efficiency first:** Filter captured bolões for the lowest service fee ($f < 35\%$). Prefer organizing a zero-fee private syndicate (official Caixa Bolão registered at a lotérica or among friends with 0% markup) over paying a 35% online surcharge whenever feasible.
2. **Enforce 100% unique combinations:** Reject multi-bet bolões whose tickets share overlapping 6-number subsets. Single-bet multiple-number bolões (`1×10`, `1×12`, `1×15`) guarantee zero internal overlap by construction.
3. **Match structure to risk preference:**
   - Choose `1×15` (or `1×12`) when you want concentrated cascade payouts and the highest single-ticket `P(any prize)` (`2.98%`) at a R$ 300–405 quota budget.
   - Choose disjoint `10×7` (or a `1×18` Lotofácil bolão for another game) when you prefer broader hit frequency at lower quota cost.
   - Re-evaluate `1×15` lower-tier rebate expectations under the 2025/26 90/5/5 payout split, where a 4-hit cascade recovers ~R$ 119/quota rather than ~R$ 597/quota.
4. **Apply anti-crowding filters:** Rank candidate bolões higher when a majority of their numbers exceed `31` (`32–60`) and avoid obvious arithmetic sequences, consecutive blocks, or publicized "hot Virada numbers."
5. **Cross-check other draws before committing:** Run `./p4lottery bolao benchmark` to compare the current Mega da Virada pool-to-volume ratio against deeply rolled-over regular Mega-Sena draws (like Draw 2979) and high-frequency alternatives (Lotofácil da Independência, Quina de São João).

For step-by-step operational instructions on capturing, ranking, and benchmarking live Caixa bolões safely with human-in-the-loop controls, see [docs/user_guides/bolao_opportunities.md](../../../docs/user_guides/bolao_opportunities.md).
