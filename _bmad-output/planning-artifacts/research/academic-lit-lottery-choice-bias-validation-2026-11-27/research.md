---
title: 'academic-lit research: Empirical Lottery Number-Choice Bias and Statistical Validation Methods'
type: 'academic-lit'
topic: 'Empirical Lottery Number-Choice Bias and Statistical Validation Methods'
decision: 'Ground lottery-engine wayfinder improvements (popularity weights, anti-crowd scorer, gambler''s-fallacy filter, validation stack) in verified published research'
source: 'native-run'
status: complete
preset: 'standard'
validation: 'normal'
created: '2026-11-27'
updated: '2026-11-27'
claims_verified: 12
claims_unverified: 1
claims_overturned: 0
bibliography: 'docs/research/references.bib'
---

# Academic Literature Research: Empirical Lottery Number-Choice Bias and Statistical Validation Methods

**Decision this research serves:** Ground upcoming `lottery-engine` wayfinder improvements in verified published research, extracting for each study its quantitative finding, jurisdiction and game, and direct mapping to one of four engine features: **popularity weights**, **anti-crowd scorer**, **gambler's-fallacy filter**, or **validation stack**.

**Project Deliverable:** The publication-formatted report using the project's scalable BibTeX citation standard (`docs/research/references.bib`) is saved at `docs/research/empirical-lottery-bias-and-validation-studies.md`.

---

## Executive Summary

Published empirical literature across Canada, the United States, Israel, Denmark, and the United Kingdom establishes a clear architectural divide for `lottery-engine`: **no number-selection algorithm can alter draw hit probabilities under fair random draws** [15], so any mathematically defensible player edge in **parimutuel** lotteries must come from **expected-value (EV) preservation via anti-crowd positioning**, while every predictive or scoring module must be gated by a **leakage-proof statistical validation stack**.

Three findings drive our engine recommendations:
1. **Crowd clustering is large, structural, and measurable on two orthogonal axes — calendar/cultural numbers and bet-slip geometry:** Canadian 6/49 studies document ~19 unpopular numbers (primarily $>31$ and $>38$) where over-bet popular combinations can be diluted to $\le 17\%$ return share [1][2], Massachusetts parimutuel numbers show date clustering and trailing `0`/`9` avoidance capable of pushing theoretical EV above $\$1.00$ [3], and >800 million Israeli lottery entries prove top-to-bottom row decay (`3.13%` → `2.17%` vs. `2.7%` uniform) plus a **100× over-representation** of geometric diagonal/vertical bet-slip patterns (`0.9%` vs. `0.009%`) [4].
2. **Sequential recency bias is NOT monotonic — it flips by lag window and granularity:** While players sharply avoid immediately drawn winners (`lag-1`) in daily numbers games (up to ~36% drop recovering over ~84 draws in fixed-odds Maryland [6]; attenuated but persistent EV-positive drop in pari-mutuel New Jersey [7]) and big-pool lotto (`1.6%–3%` drop at $t-1$ in Danish 7/36 [8]), they simultaneously **chase multi-week frequent numbers** (`+0.9%` or more in Danish 7/36 [8]) and **over-bet full prior winning combinations** [9]. A naive "favor recent numbers" filter will backfire unless restricted to *individual lag-1 balls* in *pari-mutuel* prize tiers.
3. **The validation stack needs finite-population corrections and strict out-of-sample data-snooping control:** Standard binomial hit variance and unadjusted Pearson $\chi^2$ are mathematically miscalibrated for $k$-from-$N$ draws without replacement — both require the finite-population factor $\frac{N-k}{N-1}$ (or its reciprocal $\frac{N-1}{N-k}$ for marginal $\chi^2$ uniformity tests) [14][18], especially in high-density archetypes like 15/25. All strategy evaluation must enforce expanding-origin walk-forward splits [11][12][13] and post-selection / multiple-testing control [21][22][23][24].

**Biggest Caveat:** For **Brazilian Mega-Sena**, no peer-reviewed empirical study publishing primary Caixa Econômica Federal bet-slip microdata was found; Brazilian date (`1–31`) and lucky-number (`7, 3, 13`) priors rest on institutional mathematical outreach (IMPA) and secondary press reporting (`unverified` empirically for Brazil) [5] and must be treated as configurable priors rather than hard-coded empirical constants.

---

## Study-to-Engine Feature Mapping Matrix

| Study (Citekey) | Jurisdiction & Game | Quantitative Finding | Engine Feature | Confidence |
|---|---|---|---|---|
| Ziemba et al. (1986) / Moffitt & Ziemba (2018) (`ziemba1986drz`, `moffitt2018buypot`) [1][2] | Canada — Lotto 6/49 (pari-mutuel) | ~19 unpopular numbers (incl. 1, 10, 20, 28–30, 32, 34, >38); $\text{EV} \approx \$0.45 \prod F_i$; popular combos diluted to $\le 17\%$ return share | **Popularity Weights** & **Anti-Crowd Scorer** | High (verified) |
| Chernoff (1980, 1981) (`chernoff1980massachusetts`, `chernoff1981massachusetts`) [3] | USA (MA) — Daily Numbers (pari-mutuel) | First 851 plays (1976–1978), ~40% take; date/year clustering & trailing `0`/`9` under-play; targeting unpopular numbers pushes theoretical EV $> \$1.00$ | **Popularity Weights** & **Anti-Crowd Scorer** | Medium–High (verified) |
| Polin, Ben Isaac & Aharon (2021) (`polin2021patterns`) [4] | Israel — Mifal HaPayis (1–37 + 1–7) | >800M choices, 118 draws: Row 1 `3.13%` → Row 4 `2.17%` (uniform `2.7%`); diagonal/vertical patterns `0.9%` vs `0.009%` (**100×**); +33k guesses per 1M jackpot | **Anti-Crowd Scorer** & **Popularity Weights** | High (verified) |
| IMPA & Brazilian Press (`impa_megasena`) [5] | Brazil — Mega-Sena (6/60, pari-mutuel) | $C(60,6)=50,063,860$; 1–31 calendar bias & cultural clustering (`7, 13`) increase prize-splitting (*rateio*); no primary Caixa microdata | **Popularity Weights** (configurable regional prior) | Low (`unverified` primary data) |
| Clotfelter & Cook (1993) (`clotfelter1993gamblers`) [6] | USA (MD) — Pick 3 (fixed-odds) | Sharp immediate wager drop on winning number (up to ~36% in retrieved summaries), ~84-draw recovery; zero EV gain under fixed odds | **Gambler's-Fallacy Filter** (baseline + payout-type gate) | High (verified) |
| Terrell (1994) (`terrell1994parimutuel`) [7] | USA (NJ) — Pick 3 (pari-mutuel) | Gambler's fallacy persists in pari-mutuel play (raising contrarian EV), but attenuated relative to fixed-odds Maryland | **Gambler's-Fallacy Filter** (pari-mutuel dampening) | High (verified) |
| Suetens, Galbo-Jørgensen & Tyran (2016) (`suetens2016predicting`) [8] | Denmark — Danish Lotto (7/36, pari-mutuel) | Lag-1 winning numbers drop **1.6%–3%** (gambler's fallacy, driven by men); multi-week frequent numbers rise **$\ge 0.9\%$** (hot-hand chasing) | **Gambler's-Fallacy Filter** (lag-1 only; avoid hot-hand) | High (verified) |
| Polin & Benisaac (2023) (`polin2023longitudinal`) [9] | Semiweekly lotto (118 draws, hundreds of millions of entries) | Gambler's fallacy holds for *individual* lag-1 balls, but *full winning combinations* show persistent multi-year hot-hand crowding | **Gambler's-Fallacy Filter** & **Anti-Crowd Scorer** | High (verified) |
| Kong et al. (2020) (`kong2020judgment`) [10] | Multi-prize vs. single-prize lottery | Transition between gambler's fallacy and hot-hand depends on single-prize vs. multiple-prize structure | **Gambler's-Fallacy Filter** (game-archetype hook) | Medium (verified metadata) |
| Tashman (2000); Bergmeir & Benítez (2012); Hyndman & Athanasopoulos (`tashman2000outofsample`, `bergmeir2012crossvalidation`, `hyndman_fpp3`) [11][12][13] | Universal time-series / sequential draws | Expanding/rolling-origin walk-forward CV with full recalibration prevents look-ahead leakage and single-split tail bias | **Validation Stack** (Walk-Forward Backtester) | High (verified) |
| Johnson, Kemp & Kotz (2005); Henze & Riedwyl (1998) (`johnson2005univariate`, `henze1998howtowinmore`) [14][15] | Universal $k$-from-$N$ lotteries | Exact PMF $P(X=x)$ and variance $\operatorname{Var}(X)=np(1-p)\frac{N-n}{N-1}$; FPC essential for high-density pools (e.g., 15/25 FPC = 0.417) | **Validation Stack** (Hypergeometric Null Baseline) | High (verified) |
| Wilson & Hilferty (1931); Canal (2005); Joe (1993) (`wilson1931chisquare`, `canal2005chisquare`, `joe1993uniformity`) [16][17][18] | Universal $k$-from-$N$ uniformity testing | $(X/\nu)^{1/3} \approx \mathcal{N}(1-\frac{2}{9\nu}, \frac{2}{9\nu})$ ($O(\nu^{-1})$ skewness); without-replacement ball-count $\chi^2$ scaled by $\frac{N-1}{N-k}$ | **Validation Stack** (Uniformity $\chi^2$ Diagnostic) | High (verified) |
| Bartlett (1946); Ljung & Box (1978); Box & Jenkins (1970/2015) (`bartlett1946autocorrelated`, `ljung1978lackoffit`, `box2015timeseries`) [19][20] | Universal sequential draw series | Under white noise $\operatorname{Var}(r_k) \approx 1/N$ ($\pm 1.96/\sqrt{N}$ 95% band); joint multi-lag test via Ljung–Box $Q = n(n+2)\sum_{k=1}^m \frac{r_k^2}{n-k}$ | **Validation Stack** (Autocorrelation Diagnostic) | High (verified) |
| Cox (1975); Benjamini & Hochberg (1995); White (2000); Romano & Wolf (2005) (`cox1975datasplitting`, `benjamini1995fdr`, `white2000realitycheck`, `romano2005stepwise`) [21][22][23][24] | Universal multi-strategy screening | Sample-splitting restores valid post-selection Type I error (~80% asymptotic efficiency); BH controls FDR; White/Romano–Wolf control bootstrap FWER | **Validation Stack** (Multiple-Testing Guardrail) | High (verified) |

---

## Dimension 1: Number-Choice Bias & Prize-Sharing Canon

### Ziemba et al. (Canada Lotto 6/49)
Ziemba, Brumelle, Gautier, and Schwartz (1986) [1] and Moffitt and Ziemba (2018) [2] analyzed Canadian Lotto 6/49 (pari-mutuel 6-from-49) and identified roughly **19 statistically unpopular numbers** (including `1, 10, 20, 28, 29, 30, 32, 34`, and nearly all numbers $>38$), driven primarily by calendar-date preference (`1–31`) and bet-slip geometry. Modeling non-rollover expected return per dollar as $\text{EV} \approx \$0.45 \times \prod_{j=1}^6 F_{i_j}$ where $F_i = (1/49)/p_i$, they showed that heavily played combinations ($F_i < 1$) suffer severe prize splitting — yielding **17% return share or lower** — whereas unpopular combinations ($F_i > 1$) can multiply 5/6 and 6/6 payouts several-fold [2]. Independent maximum-entropy modeling of Canadian Lotto 6/49 by Stern and Cover (1989) [25] and UK 6/49 conscious-selection studies by Simon (1999) and Farrell et al. (2000) corroborate elevated popularity for `1–31` relative to `32–49`. However, Moffitt & Ziemba (2018) emphasize two strict limits: (a) avoiding popular numbers alone rarely exceeds $\text{EV} > \$1.00$ without a **large rollover jackpot**, and (b) publishing unpopular-number lists triggers a **learning effect** that erodes the edge over time [2].

### Chernoff (1980 / 1981 — Massachusetts Numbers Game)
In MIT Technical Report No. 23 (1980) and *The Mathematical Intelligencer* (1981) [3], Herman Chernoff analyzed the **first 851 plays (1976–1978)** of the parimutuel Massachusetts Daily Numbers Game (~40% state take / 60% payout pool). Bettors clustered on personal dates and calendar years (e.g., `1976`, `1980`) while systematically under-playing numbers ending in `0` or `9` or visually non-random patterns [3]. Chernoff demonstrated that targeting neglected numbers can theoretically push expected return **above $\$1.00$ per $\$1.00$ wagered**, though practical execution faces severe variance (**gambler's ruin**) and market adaptation [3].

### Polin, Ben Isaac & Aharon (2021 — Israel Lottery Bet-Slip Geometry)
Analyzing **>800 million manually selected choices across 118 consecutive draws** of the Israeli National Lottery (*Mifal HaPayis*, main pool `1–37` in 4 horizontal rows plus supplementary power number `1–7`), Polin, Ben Isaac, and Aharon (2021) [4] quantified strong spatial and geometric biases:
- **Row popularity decay:** Against a uniform expectation of `2.7%` ($1/37$), average per-number selection fell monotonically down the bet slip: **Row 1 = 3.13%**, **Row 2 = 2.95%**, **Row 3 = 2.68%**, **Row 4 = 2.17%** [4].
- **Geometric over-representation:** Diagonal and vertical patterns accounted for **0.9%** of all manual combinations versus **0.009%** expected under uniform choice — a **100× over-representation** [4].
- **Jackpot-volume flattening:** Each additional million in prize money added ~**33,000 manual guesses** and slightly flattened popularity extremes [4].

### Brazilian Mega-Sena Evidence (Gap Report)
No peer-reviewed empirical paper publishing primary Caixa Econômica Federal bet-slip selection frequencies was retrieved in Round 1 or Round 2. Institutional mathematical outreach from **IMPA** (Marcelo Viana, Roberto Imbuzeiro) and Brazilian press commentary confirm the standard Mega-Sena combinatorics ($C(60,6) = 50,063,860$) and warn that date selections (`1–31`, especially months `1–12`), cultural "lucky" numbers (`7, 13`), and visual lines increase prize-splitting (*rateio*) risk [5] (`unverified` at primary-microdata level).

---

## Dimension 2: Sequential & Recency Bias (Gambler's-Fallacy Filter)

### Clotfelter & Cook (1993) and Terrell (1994) — Daily Numbers Games
Clotfelter and Cook (1993) [6] examined Maryland's fixed-odds daily Pick 3 lottery (`$250` flat payout, centered on March–April 1988) and found that betting volume on a winning 3-digit number drops sharply immediately after it wins (up to **~36%** in retrieved summaries) and takes roughly **84 draws (~2–3 months)** to recover to baseline. Because Maryland Pick 3 is fixed-odds, this avoidance yields **zero EV benefit**, cleanly isolating psychological bias [6]. Terrell (1994) [7] replicated the test in New Jersey's **pari-mutuel** 3-digit game, showing that the gambler's fallacy persists (raising expected payouts for contrarians who bet recent winners), but is **attenuated** relative to Maryland's fixed-odds game due to financial payout feedback [7].

### Suetens, Galbo-Jørgensen & Tyran (2016), Polin & Benisaac (2023), and Kong et al. (2020) — Big-Pool Lotto Boundary Conditions
Modern big-pool lotto studies reveal two critical reversals that constrain engine design:
1. **Horizon flip (Suetens et al., 2016):** In Denmark's weekly 7/36 Lotto, players who change numbers exhibit the gambler's fallacy at **lag-1** — reducing bets on $t-1$ winning numbers by **1.6% to 3%** (driven significantly by male players) — while simultaneously exhibiting the **hot-hand fallacy** over multi-week windows (prior 2–6 weeks), increasing bets on frequently drawn numbers by **$\ge 0.9\%$** per streak appearance [8].
2. **Granularity flip (Polin & Benisaac, 2023):** Across 118 semiweekly draws (hundreds of millions of entries), gambler's fallacy avoidance applies to **individual numbers** immediately post-draw, whereas **full prior winning combinations** suffer a small, persistent **hot-hand crowding bias** detectable across years [9].
3. **Prize-structure dependence (Kong et al., 2020):** Players shift between gambler's fallacy and hot-hand behavior depending on single-prize versus multiple-prize game structures [10].

---

## Dimension 3: Statistical Validation Methodology (Validation Stack)

1. **Walk-Forward (Expanding/Rolling-Origin) Validation:** Tashman (2000) [11], Bergmeir & Benítez (2012) [12], and Hyndman & Athanasopoulos [13] demonstrate that shuffled $k$-fold CV leaks future data in sequential series and single tail-end holdouts are vulnerable to regime anomalies. Expanding-origin walk-forward evaluation with **full recalibration at every origin** $t$ (using only $\{1,\dots,t-1\}$ to predict draw $t$) is the required baseline [11][13].
2. **Hypergeometric Hit Probabilities & Finite-Population Variance:** For a $k$-from-$N$ lottery, exact hit probabilities follow $P(X=x) = \binom{k}{x}\binom{N-k}{k-x}/\binom{N}{k}$ [15] with exact variance $\operatorname{Var}(X) = n p (1-p)\frac{N-n}{N-1}$ [14]. Omitting the finite-population correction $\frac{N-n}{N-1}$ severely overestimates variance in high-density games (e.g., in 15/25 Lotofácil, $\text{FPC} = 10/24 \approx 0.417$, inflating variance by $2.4\times$).
3. **Chi-Squared Uniformity with Wilson–Hilferty (1931) & Without-Replacement Scaling (Joe, 1993):** Wilson & Hilferty (1931) [16] proved that $(X/\nu)^{1/3} \approx \mathcal{N}\!\left(1-\frac{2}{9\nu},\;\frac{2}{9\nu}\right)$, reducing skewness to $O(\nu^{-1})$ and remaining accurate down to small $\nu$ ($3\text{–}5$) [17]. Crucially, Joe (1993) [18] proved that because $k$-from-$N$ draws sample without replacement, marginal ball counts are negatively correlated; standard Pearson $\chi^2 = \sum (O_i - E_i)^2 / E_i$ must be multiplied by **$\frac{N-1}{N-k}$** so its asymptotic null aligns with $\chi^2_{N-1}$.
4. **Lag-1 Autocorrelation ($\pm 1.96/\sqrt{N}$) & Ljung–Box Portmanteau:** Bartlett (1946) [19] derived the asymptotic variance of sample autocorrelations; under white noise ($\rho_k=0$), $\operatorname{Var}(r_k)\approx 1/N$, yielding the 95% band $\pm 1.96/\sqrt{N}$ [13][19]. Because testing many lags individually inflates Type I error, joint testing across lags $1\dots m$ uses Ljung & Box (1978) $Q = n(n+2)\sum_{k=1}^m \frac{r_k^2}{n-k} \sim \chi^2_m$ [20].
5. **Multiple Comparisons via Train/Test Split & Data-Snooping Control:** Cox (1975) [21] showed that strict sample-splitting restores valid post-selection significance levels (with ~80% asymptotic efficiency in normal means), provided the holdout is never reused for iterative tuning. When screening $M$ strategies simultaneously, Benjamini & Hochberg (1995) [22] control the False Discovery Rate (FDR), while White (2000) [23] and Romano & Wolf (2005) [24] control bootstrap Family-Wise Error Rate (FWER) against data snooping.

---

## Cross-Dimension Insights

1. **Pari-Mutuel Gate Connects Dimension 1 & Dimension 2:** Anti-crowd popularity weights, geometric-pattern penalties, and lag-1 gambler's-fallacy boosts ONLY improve expected value in **pari-mutuel** prize tiers (and even then, positive EV $> \$1.00$ typically requires a rollover jackpot [2][3]). Applying them to fixed-odds tiers (e.g., Maryland Pick 3 [6] or fixed lower tiers) produces zero EV gain.
2. **Finite-Population Correction Unifies Archetype Compatibility Across Dimension 3:** Both the hypergeometric hit-variance test [14] and Joe's (1993) without-replacement $\chi^2$ uniformity test [18] depend on the exact same finite-population factor $\frac{N-k}{N-1}$. Hardcoding binomial or multinomial approximations breaks silently on high-density games (15/25, 50/100) while looking harmless on sparse games (6/60).
3. **Anti-Crowd Scorer Must Guard Against the Hot-Hand Trap:** Combining Ziemba/Polin spatial-date anti-crowd scoring [2][4] with Suetens/Polin sequential findings [8][9] means an optimal anti-crowd ticket should: (a) down-weight `1–31` calendar numbers and top-row / diagonal / vertical slip patterns, (b) permit or mildly boost *individual* `lag-1` numbers, and (c) **penalize** multi-week "hot" streak numbers and exact historical winning combinations.

---

## Recommendations (Bound to Engine Features)

1. **Popularity Weights (`engine/` popularity model — High confidence for universal priors, Low/unverified for BR-specific weights):** Implement a parameterized, game-agnostic popularity prior $p_i$ combining calendar-date inflation ($1\text{–}31$, especially $1\text{–}12$) [1][2] and grid-row decay normalized to any bet-slip layout [4], with jurisdiction-specific cultural hooks (e.g., Brazilian `7, 13` [5]) isolated in adapter overrides rather than core logic.
2. **Anti-Crowd Scorer (High confidence):** Score candidate tickets by both multiplicative marginal unpopularity $\prod F_i$ [2] and geometric slip penalties (explicitly penalizing diagonals, verticals, and full-row runs, which are 100× over-represented [4]), gated by `is_parimutuel` metadata so fixed-odds games do not display false EV claims [6][7].
3. **Gambler's-Fallacy Filter (High confidence):** Restrict any contrarian recency bonus strictly to **individual lag-1 ($t-1$) balls** in pari-mutuel tiers [7][8], never to multi-week hot streaks (which trigger crowd hot-hand chasing [8]) and never to full prior winning combinations [9].
4. **Validation Stack (High confidence):** Enforce (a) expanding-origin walk-forward backtesting with full per-origin recalibration [11][12][13], (b) exact hypergeometric hit variance with FPC $\frac{N-k}{N-1}$ [14][15], (c) Joe's (1993) $\frac{N-1}{N-k}$-scaled uniformity $\chi^2$ evaluated via Wilson–Hilferty [16][18], (d) lag-1 ACF ($\pm 1.96/\sqrt{N}$) paired with Ljung–Box $Q$ [19][20], and (e) strict chronological holdout splitting [21] plus BH-FDR / White Reality Check when comparing multiple strategies [22][23].

---

## Open Questions

1. **Primary Brazilian Mega-Sena Choice Microdata:** Official Caixa bet-slip selection distributions (exact % share of `1–31` vs `32–60` and exact weights for `7, 3, 13`) remain unverified in peer-reviewed literature. Answering this requires either a Caixa FOIA/LAI data request or indirect econometric estimation from historical Mega-Sena winner counts vs. draw-number composition.
2. **Exact Empirical Constants Not Retrieved in Full-Text Paywalls:** Exact day-1 vs. day-3 table percentages in Clotfelter & Cook (1993), exact NJ % drop and payout lift in Terrell (1994), and exact numerical max error table for Wilson–Hilferty at $\nu \ge 3$ require full-text PDF inspection if exact calibration constants are later needed.

---

## Source Appendix

| Ref | Claim / Finding Supported | Publisher (Link) | Pub Date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | Canada 6/49 unpopular numbers & birthday bias (`ziemba1986drz`) | [Dr. Z Investments / Author Site](https://williamtziemba.com) | 1986-06 | 2026-11-27 | high |
| [2] | Canada 6/49 $F_i$ EV model, $\le 17\%$ dilution, rollover & learning limits (`moffitt2018buypot`) | [arXiv / Wilmott](https://doi.org/10.48550/arXiv.1801.02959) | 2018-01 | 2026-11-27 | high |
| [3] | MA numbers game (851 plays, 40% take, dates, trailing 0/9, EV > $1) (`chernoff1980massachusetts`, `chernoff1981massachusetts`) | [Springer — The Mathematical Intelligencer](https://doi.org/10.1007/BF03022976) | 1981-12 | 2026-11-27 | high |
| [4] | Israel lottery (>800M choices, row decay 3.13%→2.17%, 100× geometric bias) (`polin2021patterns`) | [Cambridge University Press — JDM](https://doi.org/10.1017/S193029750000807X) | 2021-07 | 2026-11-27 | high |
| [5] | Brazil Mega-Sena 1–31 & lucky-number prize-splitting outreach (`impa_megasena`) | [IMPA / Brazilian Press](https://impa.br) | 2026-11 | 2026-11-27 | low |
| [6] | MD Pick 3 fixed-odds gambler's fallacy (~36% drop, ~84-draw recovery) (`clotfelter1993gamblers`) | [INFORMS — Management Science](https://doi.org/10.1287/mnsc.39.12.1521) | 1993-12 | 2026-11-27 | high |
| [7] | NJ Pick 3 pari-mutuel gambler's fallacy attenuation & EV lift (`terrell1994parimutuel`) | [Springer — J. Risk & Uncertainty](https://doi.org/10.1007/BF01064047) | 1994-05 | 2026-11-27 | high |
| [8] | Danish 7/36 Lotto lag-1 drop (1.6%–3%) vs multi-week hot-hand (+0.9%) (`suetens2016predicting`) | [Wiley/OUP — JEEA](https://doi.org/10.1111/jeea.12147) | 2016-06 | 2026-11-27 | high |
| [9] | Individual-ball gambler's fallacy vs full-combination hot-hand crowding (`polin2023longitudinal`) | [Cambridge University Press — JDM](https://doi.org/10.1017/jdm.2023.23) | 2023-01 | 2026-11-27 | high |
| [10] | Prize-structure transition between gambler's fallacy and hot-hand (`kong2020judgment`) | [INFORMS — Management Science](https://doi.org/10.1287/mnsc.2018.3233) | 2020-02 | 2026-11-27 | medium |
| [11] | Rolling-origin out-of-sample evaluation with recalibration (`tashman2000outofsample`) | [Elsevier — IJF](https://www.semanticscholar.org) | 2000-10 | 2026-11-27 | high |
| [12] | Cross-validation validity for time-series predictors (`bergmeir2012crossvalidation`) | [Elsevier — Information Sciences](https://www.monash.edu) | 2012-05 | 2026-11-27 | high |
| [13] | Rolling-origin CV, ACF white-noise bounds, Ljung–Box (`hyndman_fpp3`) | [OTexts — FPP3](https://otexts.com/fpp3/) | 2021-01 | 2026-11-27 | high |
| [14] | Hypergeometric variance with finite-population correction (`johnson2005univariate`) | [Wiley — Univariate Discrete Distributions](https://books.google.com) | 2005-01 | 2026-11-27 | high |
| [15] | Lottery hypergeometric hit PMF & impossibility of beating fair odds (`henze1998howtowinmore`) | [A K Peters / CRC Press](https://www.routledge.com) | 1998-01 | 2026-11-27 | high |
| [16] | Wilson–Hilferty cube-root $\chi^2$ normal approximation (`wilson1931chisquare`) | [National Academy of Sciences — PNAS](https://doi.org/10.1073/pnas.17.12.684) | 1931-12 | 2026-11-27 | high |
| [17] | Comparative benchmark of $\chi^2$ normal approximations (`canal2005chisquare`) | [Elsevier — CSDA](https://www.sciencedirect.com) | 2005-04 | 2026-11-27 | high |
| [18] | Without-replacement $\frac{N-1}{N-k}$ scaling for lotto uniformity $\chi^2$ (`joe1993uniformity`) | [Elsevier — Statistics & Probability Letters](https://www.sciencedirect.com) | 1993-03 | 2026-11-27 | high |
| [19] | Asymptotic autocorrelation variance $1/N$ under white noise (`bartlett1946autocorrelated`) | [Royal Statistical Society](https://rss.onlinelibrary.wiley.com) | 1946-01 | 2026-11-27 | high |
| [20] | Ljung–Box portmanteau lack-of-fit $Q$ test (`ljung1978lackoffit`) | [Oxford University Press — Biometrika](https://academic.oup.com/biomet) | 1978-08 | 2026-11-27 | high |
| [21] | Data-splitting for valid post-selection significance (~80% efficiency) (`cox1975datasplitting`) | [Oxford University Press — Biometrika](https://doi.org/10.1093/biomet/62.2.441) | 1975-08 | 2026-11-27 | high |
| [22] | False Discovery Rate (FDR) stepwise multiple-testing control (`benjamini1995fdr`) | [Wiley — JRSS-B](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x) | 1995-01 | 2026-11-27 | high |
| [23] | Bootstrap Reality Check for data snooping (`white2000realitycheck`) | [Econometric Society — Econometrica](https://doi.org/10.1111/1468-0262.00152) | 2000-09 | 2026-11-27 | high |
| [24] | Stepwise multiple testing as formalized data snooping (`romano2005stepwise`) | [Econometric Society — Econometrica](https://doi.org/10.1111/j.1468-0262.2005.00615.x) | 2005-07 | 2026-11-27 | high |
| [25] | Maximum-entropy modeling of Canadian Lotto 6/49 (`stern1989maxentropy`) | [Taylor & Francis — JASA](https://doi.org/10.2307/3314913) | 1989-12 | 2026-11-27 | high |

---

## Staleness Map

Computed via `scripts/recon_kit.py staleness` against the `academic-lit` pack freshness policy (seminal empirical & mathematical canon have no freshness bar once checked for supersession; state-of-the-art empirical and regional claims carry a 12-month refresh window):

| Claim Class | Claims | Freshness Bar | Status / Re-check |
|---|---|---|---|
| `empirical-regional` (`[5]` BR Mega-Sena) | 1 | 12 months (`unverified` primary microdata) | Re-check by **2027-11-01** (or immediately if Caixa bet-slip microdata / Brazilian academic study is published) |
| `empirical-sota` (`[4]` Polin 2021, `[8]` Suetens 2016, `[9]` Polin & Benisaac 2023) | 3 | 12 months (watch for newer replications) | Check for 2024–2027 post-Polin/Benisaac empirical lottery bias replications on next Refresh |
| `seminal-empirical` (`[1]`, `[3]`, `[6]`, `[7]`) | 4 | No freshness bar (seminal canon) | Superseded/bounded only by `[8]`, `[9]`, `[10]` (already integrated above) |
| `methodology` (`[11]`, `[14]`, `[16]`, `[19]`, `[21]`) | 5 | No freshness bar (mathematical/statistical canon) | Stable; Wilson–Hilferty (`1931`) + Joe (`1993`) + Cox (`1975`) remain standard |

**Earliest actionable re-check:** **2027-11-01** (or sooner via `Deepen` if Brazilian Mega-Sena primary winner-count regression or Caixa microdata becomes available).
