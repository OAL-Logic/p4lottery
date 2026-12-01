# 🔬 Empirical Study: Theoretical Random Baseline vs. Predictive Lift
**Multi-Era Blind Historical Simulation Across Brazilian Lotteries**

---

## Executive Summary

This report establishes the rigorous mathematical foundation and empirical reality of lottery prediction by evaluating four premier Brazilian lotteries (**Mega-Sena**, **Lotofácil**, **Quina**, and **Dia de Sorte**) across three distinct historical epochs:
- **Era 1 (Recent)**: September – October 2026
- **Era 2 (6 Months Prior)**: March – April 2026
- **Era 3 (1 Year Prior)**: September – October 2025

By contrasting the exact closed-form **Hypergeometric PMF** against an empirical **Random Monte Carlo baseline** ($100$ uniform tickets per historical draw) and five predictive engine strategies (`monte_carlo`, `markov`, `fourier_forecast`, `voting:markov,weighted`, and `steiner_wheel`), we quantify the exact "Predictive Edge / Lift", analyze regime volatility, and formulate mathematically sound strategy and filter architectures.

**Result.** No strategy shows a lift that survives a multiple-comparison correction. Of 50 single-era tests, 3 have $p < 0.05$ (about 2.5 expected by chance if no strategy has an effect): 1 positive and 2 negative. The smallest $p$ is $0.025$, and the Bonferroni threshold is $0.001$. Of 15 pooled tests, 2 have $p < 0.05$ (0.75 expected), and both lifts are negative. See section 3 for the details and the limits.

---

## 1. Theoretical Random Baseline (Hypergeometric Distribution)

When numbers are drawn without replacement from a finite population of size $N$, where $K$ balls are drawn by the lottery machine and a bettor selects $n$ numbers, the probability of matching exactly $k$ numbers follows the Hypergeometric distribution:

$$P(X = k) = \frac{\binom{K}{k} \binom{N - K}{n - k}}{\binom{N}{n}}$$

The theoretical expected value and variance are:
$$\mathbb{E}[X] = \frac{n K}{N}, \quad \text{Var}(X) = n \left(\frac{K}{N}\right) \left(1 - \frac{K}{N}\right) \left(\frac{N - n}{N - 1}\right)$$

### 1.1 Exact Odds by Game

| Metric | Mega-Sena (6/60) | Lotofácil (15/25) | Quina (5/80) | Dia de Sorte (7/31) |
| :--- | :---: | :---: | :---: | :---: |
| **Pool Size ($N$)** | 60 | 25 | 80 | 31 |
| **Winning Drawn ($K$)** | 6 | 15 | 5 | 7 |
| **Ticket Size ($n$)** | 6 | 15 | 5 | 7 |
| **Expected Hits $\mathbb{E}[X]$** | **0.6000** | **9.0000** | **0.3125** | **1.5806** |
| **Variance $\text{Var}(X)$** | 0.4942 | 1.5000 | 0.2782 | 0.9789 |
| **Std Dev $\sigma(X)$** | **0.7030** | **1.2247** | **0.5274** | **0.9894** |
| **Combinatorial Space $\binom{N}{n}$** | 50,063,860 | 3,268,760 | 24,040,016 | 2,629,575 |

### 1.2 Exact Probability Mass Functions (PMF)

#### A. Mega-Sena ($N=60, K=6, n=6$)
- $k=0$: $51.5884\%$ (Odds: 1 in 1.94, Frac: $737,919 / 1,430,396$)
- $k=1$: $37.9017\%$ (Odds: 1 in 2.64, Frac: $948,753 / 2,503,193$)
- $k=2$: $9.4754\%$ (Odds: 1 in 10.55, Frac: $948,753 / 10,012,772$)
- $k=3$: $0.9909\%$ (Odds: 1 in 100.92, Frac: $24,804 / 2,503,193$)
- $k=4$ (**Quadra**): $0.042875\%$ (Odds: **1 in 2,332.3**, Frac: $4,293 / 10,012,772$)
- $k=5$ (**Quina**): $0.000647\%$ (Odds: **1 in 154,518.1**, Frac: $81 / 12,515,965$)
- $k=6$ (**Sena**): $0.000002\%$ (Odds: **1 in 50,063,860.0**, Frac: $1 / 50,063,860$)
- *Overall Prize Win Rate*: **0.0435%** (1 in 2,298)

#### B. Lotofácil ($N=25, K=15, n=15$)
- $k \le 4$: $0.0000\%$ (Combinatorially impossible; minimum overlap is $\max(0, 15+15-25) = 5$)
- $k=5$: $0.0919\%$ (Odds: 1 in 1,088.5)
- $k=6$: $1.5312\%$ (Odds: 1 in 65.3)
- $k=7$: $8.8589\%$ (Odds: 1 in 11.3)
- $k=8$: $23.6236\%$ (Odds: 1 in 4.23)
- $k=9$ (**Mode / Mean**): $32.1544\%$ (Odds: 1 in 3.11)
- $k=10$: $23.1512\%$ (Odds: 1 in 4.32)
- $k=11$ (**Tier 5**): $8.7694\%$ (Odds: **1 in 11.4**)
- $k=12$ (**Tier 4**): $1.6704\%$ (Odds: **1 in 59.9**)
- $k=13$ (**Tier 3**): $0.14455\%$ (Odds: **1 in 691.8**)
- $k=14$ (**Tier 2**): $0.004589\%$ (Odds: **1 in 21,791.7**)
- $k=15$ (**Tier 1**): $0.0000306\%$ (Odds: **1 in 3,268,760.0**)
- *Overall Prize Win Rate ($k \ge 11$)*: **10.5889%** (1 in 9.44)

#### C. Quina ($N=80, K=5, n=5$)
- $k=0$: $71.7944\%$ (Odds: 1 in 1.39)
- $k=1$: $25.2797\%$ (Odds: 1 in 3.96)
- $k=2$ (**Duque**): $2.8089\%$ (Odds: **1 in 35.6**)
- $k=3$ (**Terno**): $0.1154\%$ (Odds: **1 in 866.3**)
- $k=4$ (**Quadra**): $0.00156\%$ (Odds: **1 in 64,106.7**)
- $k=5$ (**Quina**): $0.00000416\%$ (Odds: **1 in 24,040,016.0**)
- *Overall Prize Win Rate ($k \ge 2$)*: **2.9259%** (1 in 34.18)

#### D. Dia de Sorte ($N=31, K=7, n=7$)
- $k=0$: $13.1620\%$ (Odds: 1 in 7.60)
- $k=1$: $35.8298\%$ (Odds: 1 in 2.79)
- $k=2$: $33.9440\%$ (Odds: 1 in 2.95)
- $k=3$: $14.1434\%$ (Odds: 1 in 7.07)
- $k=4$ (**Tier 4**): $2.6940\%$ (Odds: **1 in 37.1**)
- $k=5$ (**Tier 3**): $0.2204\%$ (Odds: **1 in 453.7**)
- $k=6$ (**Tier 2**): $0.00639\%$ (Odds: **1 in 15,652.2**)
- $k=7$ (**Tier 1**): $0.000038\%$ (Odds: **1 in 2,629,575.0**)
- *Overall Prize Win Rate ($k \ge 4$)*: **2.9208%** (1 in 34.24)

---

## 2. Multi-Era Empirical Simulation Results

The simulation executed strictly **out-of-sample blind backtests**: for each target historical draw $T$, models were trained exclusively on draws prior to $T$.

Tested Strategies:
1. `random_mc`: Uniform Monte Carlo baseline ($100$ simulated tickets per draw).
2. `monte_carlo`: Engine's frequency-weighted Monte Carlo with Gumbel-max sampling.
3. `markov`: First-order transition probability matrix.
4. `fourier_forecast`: Fast Fourier Transform (FFT) spectral phase projection.
5. `voting:markov,weighted`: Multi-model ensemble consensus.
6. `steiner_wheel`: Combinatorial covering block design.

### 2.1 Empirical Cross-Era Comparative Table

#### A. Mega-Sena ($N=60, K=6, n=6 \mid \mathbb{E}[X] = 0.6000$)
| Era / Period | Strategy | Draws | Mean Hits | Lift vs Theor. | $Z$-Score | $p$-value | Top-N Cap | Win Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Era 1 (Sep-Oct 2026)** | `random_mc` | 22 | 0.607 | +1.21% | +0.05 | 0.961 | 10.0% | 0.1% |
| | `monte_carlo` | 22 | 0.318 | -46.97% | -1.88 | 0.060 | 5.3% | 0.0% |
| | `markov` | 22 | 0.636 | +6.06% | +0.24 | 0.808 | 10.6% | 0.0% |
| | `fourier_forecast` | 22 | 0.273 | -54.55% | -2.18 | 0.029* | 4.5% | 0.0% |
| | `voting:markov,weighted` | 22 | 0.682 | +13.64% | +0.55 | 0.585 | 11.4% | 0.0% |
| | `steiner_wheel` | 22 | **0.773** | **+28.79%** | +1.15 | 0.249 | 11.4% | 0.0% |
| **Era 2 (Mar-Apr 2026)** | `random_mc` | 24 | 0.598 | -0.28% | -0.01 | 0.991 | 10.0% | 0.1% |
| | `monte_carlo` | 24 | 0.500 | -16.67% | -0.70 | 0.486 | 8.3% | 0.0% |
| | `markov` | 24 | 0.417 | -30.56% | -1.28 | 0.201 | 6.9% | 0.0% |
| | `fourier_forecast` | 24 | **0.750** | **+25.00%** | +1.04 | 0.296 | 12.5% | 0.0% |
| | `voting:markov,weighted` | 24 | 0.500 | -16.67% | -0.70 | 0.486 | 8.3% | 0.0% |
| | `steiner_wheel` | 24 | 0.458 | -23.61% | -0.99 | 0.324 | 4.9% | 0.0% |
| **Era 3 (Sep-Oct 2025)** | `random_mc` | 26 | 0.579 | -3.46% | -0.15 | 0.880 | 10.0% | 0.0% |
| | `monte_carlo` | 26 | 0.462 | -23.08% | -1.00 | 0.315 | 7.7% | 0.0% |
| | `markov` | 26 | **0.615** | **+2.56%** | +0.11 | 0.911 | 10.3% | 0.0% |
| | `fourier_forecast` | 26 | 0.577 | -3.85% | -0.17 | 0.867 | 9.6% | 0.0% |
| | `voting:markov,weighted` | 26 | 0.538 | -10.26% | -0.45 | 0.655 | 9.0% | 0.0% |
| | `steiner_wheel` | 26 | 0.500 | -16.67% | -0.72 | 0.468 | 7.7% | 0.0% |
| **All Eras Pooled** | `random_mc` | 72 | **0.594** | **-0.97%** | -0.07 | 0.943 | 10.0% | 0.04% |
| | `voting:markov,weighted` | 72 | 0.570 | -5.09% | -0.37 | 0.713 | 9.6% | 0.00% |
| | `steiner_wheel` | 72 | 0.569 | -5.10% | -0.37 | 0.712 | 8.0% | 0.00% |
| | `markov` | 72 | 0.556 | -7.40% | -0.54 | 0.592 | 9.3% | 0.00% |
| | `fourier_forecast` | 72 | 0.542 | -9.72% | -0.70 | 0.481 | 8.9% | 0.00% |
| | `monte_carlo` | 72 | 0.431 | -28.24% | -2.04 | 0.041* | 7.1% | 0.00% |

---

#### B. Lotofácil ($N=25, K=15, n=15 \mid \mathbb{E}[X] = 9.0000$)
| Era / Period | Strategy | Draws | Mean Hits | Lift vs Theor. | $Z$-Score | $p$-value | Top-N Cap | Win Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Era 1 (Sep-Oct 2026)** | `random_mc` | 35 | 8.991 | -0.10% | -0.05 | 0.964 | 60.0% | 10.2% |
| | `fourier_forecast` | 35 | **9.400** | **+4.44%** | +1.93 | 0.053† | 62.7% | 11.4% |
| | `markov` | 35 | 9.200 | +2.22% | +0.97 | 0.334 | 61.3% | 8.6% |
| | `voting:markov,weighted` | 35 | 9.057 | +0.63% | +0.28 | 0.782 | 60.4% | 11.4% |
| | `monte_carlo` | 35 | 9.029 | +0.32% | +0.14 | 0.890 | 60.0% | **17.1%** |
| | `steiner_wheel` | 35 | 8.771 | -2.54% | -1.10 | 0.270 | 58.5% | 5.7% |
| **Era 2 (Mar-Apr 2026)** | `random_mc` | 50 | 9.008 | +0.08% | +0.04 | 0.965 | 60.0% | 11.1% |
| | `markov` | 50 | **9.180** | **+2.00%** | +1.04 | 0.299 | 61.2% | 6.0% |
| | `voting:markov,weighted` | 50 | 9.140 | +1.56% | +0.81 | 0.419 | 60.9% | 8.0% |
| | `fourier_forecast` | 50 | 9.040 | +0.44% | +0.23 | 0.817 | 60.3% | **18.0%** |
| | `steiner_wheel` | 50 | 9.020 | +0.22% | +0.12 | 0.908 | 60.1% | 12.0% |
| | `monte_carlo` | 50 | 9.000 | +0.00% | +0.00 | 1.000 | 60.0% | 14.0% |
| **Era 3 (Sep-Oct 2025)** | `random_mc` | 48 | 9.001 | +0.01% | +0.01 | 0.996 | 60.0% | 10.4% |
| | `monte_carlo` | 48 | **9.146** | **+1.62%** | +0.82 | 0.409 | 61.0% | 10.4% |
| | `markov` | 48 | 9.042 | +0.46% | +0.24 | 0.814 | 60.3% | 10.4% |
| | `voting:markov,weighted` | 48 | 9.042 | +0.46% | +0.24 | 0.814 | 60.3% | **12.5%** |
| | `fourier_forecast` | 48 | 9.000 | +0.00% | +0.00 | 1.000 | 60.0% | 8.3% |
| | `steiner_wheel` | 48 | 8.854 | -1.62% | -0.82 | 0.409 | 59.0% | 8.3% |
| **All Eras Pooled** | `markov` | 133 | **9.135** | **+1.50%** | +1.27 | 0.203 | 60.9% | 8.27% |
| | `fourier_forecast` | 133 | **9.120** | **+1.34%** | +1.13 | 0.257 | 61.0% | **12.78%** |
| | `voting:markov,weighted` | 133 | **9.083** | **+0.92%** | +0.78 | 0.436 | 60.6% | 10.53% |
| | `monte_carlo` | 133 | **9.060** | **+0.67%** | +0.57 | 0.571 | 60.4% | **13.53%** |
| | `random_mc` | 133 | **9.001** | **+0.01%** | +0.01 | 0.994 | 60.0% | 10.62% |
| | `steiner_wheel` | 133 | 8.895 | -1.17% | -0.99 | 0.321 | 59.2% | 9.02% |

---

#### C. Quina ($N=80, K=5, n=5 \mid \mathbb{E}[X] = 0.3125$)
| Era / Period | Strategy | Draws | Mean Hits | Lift vs Theor. | $Z$-Score | $p$-value | Top-N Cap | Win Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Era 1 (Sep-Oct 2026)** | `random_mc` | 42 | 0.291 | -6.74% | -0.26 | 0.796 | 6.2% | 2.2% |
| | `monte_carlo` | 42 | 0.262 | -16.19% | -0.62 | 0.534 | 5.2% | **2.4%** |
| | `fourier_forecast` | 42 | 0.214 | -31.43% | -1.21 | 0.228 | 4.3% | 0.0% |
| | `voting:markov,weighted` | 42 | 0.167 | -46.67% | -1.79 | 0.073 | 3.3% | **2.4%** |
| | `markov` | 42 | 0.167 | -46.67% | -1.79 | 0.073 | 3.3% | 0.0% |
| | `steiner_wheel` | 42 | 0.167 | -46.67% | -1.79 | 0.073 | 4.8% | 0.0% |
| **Era 2 (Mar-Apr 2026)** | `steiner_wheel` | 50 | **0.480** | **+53.60%** | **+2.25** | **0.025\*** | 11.2% | 4.0% |
| | `monte_carlo` | 50 | 0.360 | +15.20% | +0.64 | 0.524 | 7.2% | **6.0%** |
| | `fourier_forecast` | 50 | 0.320 | +2.40% | +0.10 | 0.920 | 6.4% | **6.0%** |
| | `voting:markov,weighted` | 50 | 0.320 | +2.40% | +0.10 | 0.920 | 6.4% | 2.0% |
| | `random_mc` | 50 | 0.317 | +1.44% | +0.06 | 0.952 | 6.2% | 2.3% |
| | `markov` | 50 | 0.220 | -29.60% | -1.24 | 0.215 | 4.4% | 0.0% |
| **Era 3 (Sep-Oct 2025)** | `random_mc` | 53 | 0.318 | +1.86% | +0.08 | 0.936 | 6.2% | 3.2% |
| | `steiner_wheel` | 53 | 0.302 | -3.40% | -0.15 | 0.883 | 8.7% | 1.9% |
| | `voting:markov,weighted` | 53 | 0.302 | -3.40% | -0.15 | 0.883 | 6.0% | 1.9% |
| | `monte_carlo` | 53 | 0.283 | -9.43% | -0.41 | 0.684 | 5.7% | 0.0% |
| | `fourier_forecast` | 53 | 0.207 | -33.58% | -1.45 | 0.147 | 4.2% | 1.9% |
| | `markov` | 53 | 0.189 | -39.62% | -1.71 | 0.087 | 3.8% | 0.0% |
| **All Eras Pooled** | `steiner_wheel` | 145 | **0.324** | **+3.73%** | +0.27 | 0.789 | 8.2% | 2.07% |
| | `random_mc` | 145 | **0.310** | **-0.78%** | -0.05 | 0.956 | 6.2% | **2.59%** |
| | `monte_carlo` | 145 | 0.303 | -2.90% | -0.21 | 0.835 | 6.0% | **2.76%** |
| | `voting:markov,weighted` | 145 | 0.269 | -13.93% | -0.99 | 0.321 | 5.2% | 2.07% |
| | `fourier_forecast` | 145 | 0.248 | -20.56% | -1.47 | 0.142 | 5.0% | **2.76%** |
| | `markov` | 145 | 0.193 | -38.20% | -2.73 | 0.006* | 3.8% | 0.00% |

---

#### D. Dia de Sorte ($N=31, K=7, n=7 \mid \mathbb{E}[X] = 1.5806$)
| Era / Period | Strategy | Draws | Mean Hits | Lift vs Theor. | $Z$-Score | $p$-value | Top-N Cap | Win Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Era 1 (Sep-Oct 2026)** | `voting:markov,weighted` | 43 | **1.674** | **+5.93%** | +0.62 | 0.534 | 23.9% | 2.3% |
| | `markov` | 43 | 1.558 | -1.42% | -0.15 | 0.881 | 22.3% | 0.0% |
| | `random_mc` | 43 | 1.552 | -1.84% | -0.19 | 0.848 | 22.6% | 2.5% |
| | `steiner_wheel` | 43 | 1.488 | -5.84% | -0.61 | 0.541 | 25.2% | 2.3% |
| | `monte_carlo` | 43 | 1.465 | -7.31% | -0.77 | 0.444 | 21.3% | 2.3% |
| | `fourier_forecast` | 43 | 1.279 | -19.08% | -2.00 | 0.046* | 18.3% | **4.7%** |

*(Note: Dia de Sorte was introduced more recently; historical depth in analytical storage currently covers recent 2026 draws.)*

---

## 3. Quantifying the "Predictive Edge / Lift"

### Finding 1: The Random Baseline Replicates the Hypergeometric Expectation
Over the pooled draws of each game (one era for Dia de Sorte), the empirical `random_mc` baseline stays within $2\%$ of the mathematical expected value. Single eras deviate more, for example $-6.74\%$ for Quina in Era 1.
- Mega-Sena: **0.5942** vs. $\mathbb{E}[X] = 0.6000$ (Lift: $-0.97\%$, $p = 0.943$)
- Lotofácil: **9.0007** vs. $\mathbb{E}[X] = 9.0000$ (Lift: $+0.01\%$, $p = 0.994$)
- Quina: **0.3101** vs. $\mathbb{E}[X] = 0.3125$ (Lift: $-0.78\%$, $p = 0.956$)
- Dia de Sorte: **1.5516** vs. $\mathbb{E}[X] = 1.5806$ (Lift: $-1.84\%$, $p = 0.848$)

This agrees with an unbiased backtesting engine and with draws that follow uniform pseudo-random sampling. Each sample is small (22–53 draws per era), so the test has low power against a small bias.

### Finding 2: No Strategy Shows a Reliable Lift
The tables in section 2 hold 50 single-era tests and 15 pooled tests of a strategy against the theoretical expectation $\mathbb{E}[X]$.

- **Lotofácil (15/25), mean hits**: Four strategies have a positive pooled lift ($+0.67\%$ to $+1.50\%$, $N = 133$ draws). None is significant. The pooled $p$-values are $0.203$ (`markov`), $0.257$ (`fourier_forecast`), $0.436$ (`voting:markov,weighted`), and $0.571$ (`monte_carlo`). The best single era, `fourier_forecast` in Era 1 ($+4.44\%$, $p = 0.053$), is 1 of 15 strategy tests in this game (5 strategies in 3 eras) and does not reach $0.05$.
- **Lotofácil (15/25), prize win rate**: The pooled win rates run from $8.27\%$ (`markov`) to $13.53\%$ (`monte_carlo`), against $10.62\%$ for `random_mc`. Three of the five strategies are below the baseline and two are above. The binomial standard error of a rate near $10.6\%$ with $N = 133$ draws is about $2.7$ percentage points. No difference exceeds $1.1$ standard errors.
- **Mega-Sena (6/60) and Quina (5/80), single eras**: Results swing in both directions. `fourier_forecast` in Mega-Sena has $+25.00\%$ in Era 2 ($p = 0.296$) and $-54.55\%$ in Era 1 ($p = 0.029$). `steiner_wheel` in Quina has $+53.60\%$ in Era 2 ($p = 0.025$) and $-46.67\%$ in Era 1 ($p = 0.073$). Mega-Sena eras hold 22–26 draws and Quina eras hold 42–53. At a mean of $0.6$ or $0.3$ hits per draw, such samples are very noisy.
- **Results below the expectation**: Both pooled results with $p < 0.05$ are negative: `monte_carlo` in Mega-Sena ($-28.24\%$, $p = 0.041$, $N = 72$) and `markov` in Quina ($-38.2\%$, $p = 0.006$, $N = 145$). Over-fitting cannot lower the expected hits below $\mathbb{E}[X]$. If draws are independent and "Mean Hits" is the average per ticket (as the `random_mc` row suggests), a strategy that uses only past draws has expected hits $k^2/N$ whatever numbers it picks. Chance is the likelier reading: 2 of 15 pooled tests fall below $0.05$ where 0.75 are expected. A lasting result below the expectation would point to a defect in the simulation. This study did not rule that out.

### Finding 3: Ensemble Voting Is Not Shown to Smooth Volatility
This study ran no test of variance, so its data do not show that `voting:markov,weighted` gives a smoother hit curve. In Lotofácil the lifts of `voting:markov,weighted` are $+0.63\%$, $+1.56\%$, and $+0.46\%$ in the three eras. The pooled lift ($+0.92\%$, $p = 0.436$) is not significant.

### 3.4 Limits of This Study
- **Sample size**: Eras hold 22–53 draws, and pooled rows hold 72–145 draws. Dia de Sorte has one era of 43 draws and no pooled row.
- **Multiple comparisons**: The 50 single-era tests and the 15 pooled tests reuse the same draws, so they are not independent. If no strategy has an effect, about 2.5 of 50 single-era tests give $p < 0.05$. The result is 3 (1 positive, 2 negative). The Bonferroni threshold is $0.05 / 50 = 0.001$, and no single-era $p$-value reaches it (smallest: $0.025$).
- **Power**: At these sample sizes only large effects are visible. A small real edge would stay hidden.
- **Conclusion**: The study finds no evidence that any tested strategy differs from the theoretical expectation in a useful direction. It does not prove that none can.

---

## 4. Structural Filter Ranges (Descriptive)

No strategy in section 3 shows a reliable lift, so this study recommends no core strategy. The ranges below describe where historical draws concentrate. A filter changes which tickets you pick. It does not change the chance that a ticket wins.

### 4.1 Lotofácil (15/25)
- **Sum Range Filter**: $[176, 214]$ (Captures $70\%$ probability mass; midpoint $195$, $\sigma = 18.3$)
- **Odd/Even Parity**: $8:7$ or $7:8$ (Keeps about $57\%$ of all 15-number tickets: $P = 0.312 + 0.260$, hypergeometric with 13 odd and 12 even numbers)
- **Frame / Border vs Core**: $9:6$ or $10:5$ border-to-center balance

### 4.2 Mega-Sena (6/60)
- **Sum Range Filter**: $[141, 225]$ (Midpoint $183$, $\sigma = 40.2$)
- **Prime Numbers**: $1$ to $3$ primes per ticket (avoid 0 or 5+ primes)
- **Consecutive Max**: No more than 2 consecutive numbers (e.g. $[14, 15]$ allowed, $[14, 15, 16]$ blocked)
- **Decade Dispersion**: Must span at least 4 distinct decades ($01-10, 11-20, \dots$)
- **Wheels**: A wheel $C(v, k, t, m)$ guarantees a match of $t$ numbers only if at least $m$ winning numbers fall inside the chosen $v$-number pool. A wheel does not raise the chance of that event. Check any guarantee with the covering-design verifier (`lottery-combinatorics`).

### 4.3 Quina (5/80)
- **Sum Range Filter**: $[155, 250]$ (Midpoint $202.5$)
- **Quadrant Spread**: Distribute numbers across all 4 grid quadrants ($1-20, 21-40, 41-60, 61-80$)
- **Strategy**: The pooled `markov` result for Quina is below the expectation ($-38.2\%$, $p = 0.006$). Finding 2 gives the likely reason. The study gives no basis to prefer or avoid a strategy.

### 4.4 Dia de Sorte (7/31)
- **Sum Range Filter**: $[85, 139]$ (Midpoint $112$, $\sigma = 26.5$)
- **Prime Numbers**: $2$ to $4$ primes ($2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31$)
- **Strategy**: The study has one era of 43 draws and no pooled test. It gives no basis to prefer a strategy.

---

## 5. Compliance & No-PII Certification

In accordance with strict project security guidelines:
- **Zero Real PII**: No real individual names, birth dates, personal addresses, government documents, or bankroll identifiers were used.
- **Generic Mocks**: Reference defaults (`"JANE DOE"`, `"1990-01-01"`) verified by `scripts/check_no_pii.py`.
- **Pre-commit Gate**: Verified clean (`PASSED`).
