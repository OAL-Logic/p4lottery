# Empirical Lottery Choice Bias, Prize Sharing, and Statistical Validation: Research Grounding for `lottery-engine`

> **Document Type:** Academic Literature Review & Engine Feature Mapping  
> **Date:** 2026-11-27  
> **Master Bibliography:** [`docs/research/references.bib`](./references.bib) (BibTeX — canonical source for scalable citation management)  
> **Deep Recon Run Workspace:** [`_bmad-output/planning-artifacts/research/academic-lit-lottery-choice-bias-validation-2026-11-27/research.md`](../../_bmad-output/planning-artifacts/research/academic-lit-lottery-choice-bias-validation-2026-11-27/research.md)

---

## 1. Executive Summary & Architectural Verdict

No number-selection algorithm can alter the objective draw probability of a fair lottery ([Henze & Riedwyl, 1998](#henze1998howtowinmore)). Consequently, every mathematically grounded improvement to `lottery-engine` falls into one of two domains:

1. **Expected-Value (EV) Preservation in Pari-Mutuel Games:** Exploiting documented human number-selection biases — calendar dates, cultural numbers, bet-slip geometry, and lag-1 recency avoidance — to minimize prize sharing (*rateio*) without distorting uniform draw odds.
2. **Rigorous Statistical Validation:** Preventing look-ahead bias, finite-population variance miscalibration, and multi-strategy data snooping across all game archetypes (sparse single-pool `6/60`, high-density `15/25`, multi-pool `5/69 + 1/26`, and daily numbers).

---

## 2. Master Study-to-Engine Feature Mapping

| Study & Citekey | Jurisdiction & Game | Quantitative Finding | Engine Feature Mapping | Evidence Tier |
|---|---|---|---|---|
| **Ziemba et al. (1986)** [`ziemba1986drz`](#ziemba1986drz); **Moffitt & Ziemba (2018)** [`moffitt2018buypot`](#moffitt2018buypot); **Stern & Cover (1989)** [`stern1989maxentropy`](#stern1989maxentropy) | **Canada** — Lotto 6/49 (pari-mutuel) | Identified ~**19 unpopular numbers** (incl. `1, 10, 20, 28, 29, 30, 32, 34`, and nearly all numbers `> 38`) due to `1–31` calendar bias and slip geometry. Non-rollover $\text{EV} \approx \$0.45 \prod_{j=1}^6 F_{i_j}$ where $F_i = (1/49)/p_i$; popular combos can be diluted to **$\le 17\%$ return share**, while unpopular combos multiply 5/6 & 6/6 prizes several-fold. | **Popularity Weights** & **Anti-Crowd Scorer** | Book / Preprint + Peer-reviewed corroboration |
| **Chernoff (1980, 1981)** [`chernoff1980massachusetts`](#chernoff1980massachusetts), [`chernoff1981massachusetts`](#chernoff1981massachusetts) | **USA (Massachusetts)** — Daily Numbers Game (pari-mutuel) | Analyzed the **first 851 plays (1976–1978)** under a ~**40% state take** (60% payout pool). Players clustered on personal dates/years (`1976`, `1980`) and under-bet trailing digits `0` and `9`; targeting unpopular numbers theoretically pushes $\text{EV} > \$1.00$ per $\$1.00$ wagered, bounded by gambler's ruin and learning erosion. | **Popularity Weights** & **Anti-Crowd Scorer** | Technical Report + Peer-reviewed |
| **Polin, Ben Isaac & Aharon (2021)** [`polin2021patterns`](#polin2021patterns) | **Israel** — National Lottery (*Mifal HaPayis*, `1–37` in 4 rows + `1–7` power ball) | Across **>800 million manual choices** (118 draws; uniform = `2.7%`), per-number selection decays down the slip: **Row 1 = 3.13%**, **Row 2 = 2.95%**, **Row 3 = 2.68%**, **Row 4 = 2.17%**. Diagonal/vertical geometric patterns occur in **0.9%** of tickets vs. **0.009%** uniform (**100× over-representation**). Each +1M jackpot adds ~**33,000** manual guesses and slightly flattens extremes. | **Anti-Crowd Scorer** & **Popularity Weights** | Peer-reviewed (*JDM*) |
| **IMPA & Brazilian Press** [`impa_megasena`](#impa_megasena) | **Brazil** — Mega-Sena (`6/60`, pari-mutuel) | $C(60,6) = 50,063,860$ equiprobable combos; `1–31` calendar dates (especially `1–12`), cultural "lucky" numbers (`7, 13`), and visual lines elevate prize-splitting (*rateio*) risk. **Gap:** No peer-reviewed primary Caixa bet-slip microdata dataset found. | **Popularity Weights** (jurisdiction adapter prior; *unverified primary microdata*) | Institutional outreach / Press |
| **Clotfelter & Cook (1993)** [`clotfelter1993gamblers`](#clotfelter1993gamblers) | **USA (Maryland)** — Pick 3 Daily Numbers (fixed-odds, `$250` flat) | Wagers on a winning 3-digit number drop sharply immediately after a win (up to **~36%** in retrieved summaries) and recover over **~84 draws (~2–3 months)**. Fixed odds ⇒ **zero EV impact**, cleanly isolating psychological bias. | **Gambler's-Fallacy Filter** (baseline + fixed-odds gate) | Peer-reviewed (*Management Science*) |
| **Terrell (1994)** [`terrell1994parimutuel`](#terrell1994parimutuel) | **USA (New Jersey)** — Pick 3 Daily Numbers (pari-mutuel) | Confirms gambler's fallacy persists in pari-mutuel play — raising expected payouts for contrarians betting recent winners — but is **attenuated** relative to fixed-odds Maryland due to payout feedback. | **Gambler's-Fallacy Filter** (pari-mutuel dampening) | Peer-reviewed (*J. Risk & Uncertainty*) |
| **Suetens, Galbo-Jørgensen & Tyran (2016)** [`suetens2016predicting`](#suetens2016predicting) | **Denmark** — Danish Lotto (`7/36`, weekly pari-mutuel) | Among players who change numbers, **lag-1 ($t-1$) winners drop 1.6%–3%** in selection (gambler's fallacy, driven by men), whereas **multi-week frequent numbers (2–6 weeks) rise $\ge 0.9\%$** per streak appearance (hot-hand fallacy). | **Gambler's-Fallacy Filter** (strictly lag-1; penalize multi-week hot chasing) | Peer-reviewed (*JEEA*) |
| **Polin & Benisaac (2023)** [`polin2023longitudinal`](#polin2023longitudinal) | **Semiweekly Lotto** (118 draws, hundreds of millions of entries) | **Granularity split:** Gambler's fallacy holds for *individual* lag-1 balls (fading over time), whereas *full prior winning combinations* exhibit a persistent **hot-hand crowding bias** across years. | **Gambler's-Fallacy Filter** & **Anti-Crowd Scorer** | Peer-reviewed (*JDM*) |
| **Kong, Granic, Lambert & Teo (2020)** [`kong2020judgment`](#kong2020judgment) | **Single-prize vs. Multi-prize Lotteries** | Transition between gambler's fallacy and hot-hand fallacy depends systematically on **prize structure** (single-prize vs. multiple-prize tiers). | **Gambler's-Fallacy Filter** (game-archetype hook) | Peer-reviewed (*Management Science*) |
| **Tashman (2000)** [`tashman2000outofsample`](#tashman2000outofsample); **Bergmeir & Benítez (2012)** [`bergmeir2012crossvalidation`](#bergmeir2012crossvalidation); **Hyndman & Athanasopoulos** [`hyndman_fpp3`](#hyndman_fpp3) | **Universal** — Sequential / Time-Series Draws | Expanding/rolling-origin walk-forward CV with full coefficient recalibration prevents look-ahead leakage (unlike shuffled $k$-fold CV) and avoids tail-end vulnerability of a single OOS split. | **Validation Stack** (Walk-Forward Backtester) | Peer-reviewed + Textbook |
| **Johnson, Kemp & Kotz (2005)** [`johnson2005univariate`](#johnson2005univariate); **Henze & Riedwyl (1998)** [`henze1998howtowinmore`](#henze1998howtowinmore) | **Universal** — $k$-from-$N$ Lotteries | Exact hit PMF $P(X=x)=\frac{\binom{k}{x}\binom{N-k}{k-x}}{\binom{N}{k}}$ and finite-population variance $\operatorname{Var}(X)=np(1-p)\frac{N-n}{N-1}$. Omitting $\text{FPC}=\frac{N-n}{N-1}$ overestimates variance by $2.4\times$ on `15/25`. | **Validation Stack** (Hypergeometric Null Baseline) | Textbook / Monograph |
| **Wilson & Hilferty (1931)** [`wilson1931chisquare`](#wilson1931chisquare); **Canal (2005)** [`canal2005chisquare`](#canal2005chisquare); **Joe (1993)** [`joe1993uniformity`](#joe1993uniformity) | **Universal** — $k$-from-$N$ Uniformity Testing | Cube-root transform $(X/\nu)^{1/3} \approx \mathcal{N}(1-\frac{2}{9\nu},\frac{2}{9\nu})$ reduces skewness to $O(\nu^{-1})$ (accurate down to $\nu\approx 3\text{–}5$). Without-replacement marginal ball-count $\chi^2$ must be scaled by **$\frac{N-1}{N-k}$** (Joe, 1993). | **Validation Stack** (Uniformity $\chi^2$ Diagnostic) | Peer-reviewed (*PNAS*, *CSDA*, *SPL*) |
| **Bartlett (1946)** [`bartlett1946autocorrelated`](#bartlett1946autocorrelated); **Ljung & Box (1978)** [`ljung1978lackoffit`](#ljung1978lackoffit); **Box et al. (2015)** [`box2015timeseries`](#box2015timeseries) | **Universal** — Sequential Draw Diagnostics | Under white noise ($\rho_k=0$), $\operatorname{Var}(r_k)\approx 1/N$ giving 95% confidence band **$\pm 1.96/\sqrt{N}$**. Multi-lag joint test requires Ljung–Box $Q=n(n+2)\sum_{k=1}^m\frac{r_k^2}{n-k}\sim\chi^2_m$. | **Validation Stack** (Autocorrelation Diagnostic) | Peer-reviewed (*JRSS*, *Biometrika*) |
| **Cox (1975)** [`cox1975datasplitting`](#cox1975datasplitting); **Benjamini & Hochberg (1995)** [`benjamini1995fdr`](#benjamini1995fdr); **White (2000)** [`white2000realitycheck`](#white2000realitycheck); **Romano & Wolf (2005)** [`romano2005stepwise`](#romano2005stepwise) | **Universal** — Multi-Strategy Screening | Strict data-splitting restores valid post-selection Type I error (~**80% asymptotic efficiency** in normal means). BH controls FDR; White Reality Check & Romano–Wolf control bootstrap FWER against data snooping. | **Validation Stack** (Multiple-Testing Guardrail) | Peer-reviewed (*Biometrika*, *JRSS-B*, *Econometrica*) |

---

## 3. Deep Dive by Engine Feature

### 3.1 Popularity Weights & Anti-Crowd Scorer

- **Multiplicative Popularity Model (Canada 6/49):** [Ziemba et al. (1986)](#ziemba1986drz) and [Moffitt & Ziemba (2018)](#moffitt2018buypot) model non-rollover expected return per dollar as:
  $$\text{EV} \approx \tau \prod_{j=1}^{k} F_{i_j}, \qquad F_i = \frac{1/N}{p_i}$$
  where $\tau$ is the game's base payout ratio ($\approx 0.45$ in Canada 6/49), $1/N$ is uniform selection probability, and $p_i$ is crowd selection probability. Because $F_i$ compounds multiplicatively across all $k$ balls, selecting 6 popular date numbers (`1–31`) can crush effective return share to $\le 17\%$, whereas unpopular numbers (`> 31`, `> 38`, trailing `0`/`9` per [Chernoff, 1981](#chernoff1981massachusetts)) preserve full pari-mutuel payouts.
- **Spatial & Geometric Bet-Slip Penalties (Israel 1–37):** [Polin, Ben Isaac, & Aharon (2021)](#polin2021patterns) prove that marginal popularity weights alone are insufficient — **100× over-representation** of diagonal and vertical geometric lines (`0.9%` vs. `0.009%`) and monotonic top-to-bottom row decay (`3.13%` → `2.17%`) require a **grid-aware geometric penalty** parameterized by each game's physical/digital bet-slip layout (e.g., `6×10` for Mega-Sena, `5×5` for Lotofácil, `7×7` for 6/49).
- **Operational Guardrails:**
  1. **Pari-Mutuel Gate:** Only activate EV/crowd-avoidance scoring on pari-mutuel prize tiers; fixed-odds games have zero prize-sharing gain ([Clotfelter & Cook, 1993](#clotfelter1993gamblers)).
  2. **Rollover & Learning Caveats:** Unpopular numbers improve *conditional* payout size, but positive net EV ($> 1.0$) generally requires a large rollover jackpot and decays as syndicates adapt ([Moffitt & Ziemba, 2018](#moffitt2018buypot); [Chernoff, 1981](#chernoff1981massachusetts)).
  3. **Brazilian Mega-Sena Adapter Prior:** Because no peer-reviewed Caixa bet-slip microdata dataset was located ([IMPA outreach](#impa_megasena)), Brazilian cultural priors (`1–31`, `7, 3, 13`) must live as configurable jurisdiction overrides in `engine/adapters/br/`, clearly tagged as unverified empirical priors until calibrated against draw-level winner-count regressions.

### 3.2 Gambler's-Fallacy Filter (Anti-Recency Crowd Adjustment)

- **Daily Numbers Baseline:** [Clotfelter & Cook (1993)](#clotfelter1993gamblers) (Maryland Pick 3, fixed-odds) established sharp immediate avoidance (up to ~36%, ~84-draw recovery), and [Terrell (1994)](#terrell1994parimutuel) (New Jersey Pick 3, pari-mutuel) confirmed that pari-mutuel incentives attenuate — but do not eliminate — the bias, leaving positive contrarian EV.
- **Big-Pool Lotto Rules (Avoid the Hot-Hand Trap):**
  1. **Lag-1 Only:** In Danish 7/36 Lotto, [Suetens, Galbo-Jørgensen, & Tyran (2016)](#suetens2016predicting) found that crowd avoidance applies to **immediately preceding draw ($t-1$) numbers** (`-1.6%` to `-3%`), while multi-week frequent numbers (prior 2–6 weeks) experience **hot-hand chasing** (`+0.9%` or more). Therefore, the filter must apply a mild contrarian boost *only* to `lag-1` balls and **penalize** multi-week "hot" streaks.
  2. **Individual Balls, Never Full Combinations:** [Polin & Benisaac (2023)](#polin2023longitudinal) proved that while individual `lag-1` numbers are under-bet, **full prior winning combinations** attract persistent hot-hand copycats for years. The engine should explicitly block or heavily penalize exact historical winning tuples.
  3. **Prize-Structure Hook:** Per [Kong, Granic, Lambert, & Teo (2020)](#kong2020judgment), filter strength should be configurable per game archetype (single-prize vs. multi-tier pari-mutuel).

### 3.3 Statistical Validation Stack

1. **Expanding-Origin Walk-Forward Backtesting ([Tashman, 2000](#tashman2000outofsample); [Bergmeir & Benítez, 2012](#bergmeir2012crossvalidation); [Hyndman & Athanasopoulos](#hyndman_fpp3)):**
   - For every evaluation draw $t \in \{t_0+1, \dots, T\}$, fit/recalibrate all strategy weights strictly on $\{1, \dots, t-1\}$. Never shuffle folds or normalize features across the full archive.
2. **Hypergeometric Hit Distribution & Variance ([Johnson, Kemp, & Kotz, 2005](#johnson2005univariate); [Henze & Riedwyl, 1998](#henze1998howtowinmore)):**
   - For any $k$-from-$N$ game (or $n$-pick ticket against $D$-ball draw):
     $$E[X] = n\frac{D}{N}, \qquad \operatorname{Var}(X) = n\frac{D}{N}\left(1 - \frac{D}{N}\right)\underbrace{\left(\frac{N - n}{N - 1}\right)}_{\text{FPC}}$$
   - Always use exact hypergeometric variance; omitting the FPC distorts $z$-scores dramatically on high-density archetypes (e.g., `15/25` where $\text{FPC} = 10/24 \approx 0.417$).
3. **Without-Replacement Uniformity $\chi^2$ + Wilson–Hilferty Transform ([Joe, 1993](#joe1993uniformity); [Wilson & Hilferty, 1931](#wilson1931chisquare); [Canal, 2005](#canal2005chisquare)):**
   - Because balls within a single $k$-from-$N$ draw are sampled *without* replacement, scale the marginal ball-frequency Pearson statistic by $\frac{N-1}{N-k}$ ([Joe, 1993](#joe1993uniformity)):
     $$X^2_{\text{adj}} = \frac{N - 1}{N - k} \sum_{i=1}^{N} \frac{(O_i - E_i)^2}{E_i} \;\dot{\sim}\; \chi^2_{N-1}$$
   - Convert $X^2_{\text{adj}}$ to an approximate standard normal $Z$-score via [Wilson & Hilferty (1931)](#wilson1931chisquare) ($\nu = N - 1$):
     $$Z = \frac{\left(X^2_{\text{adj}} / \nu\right)^{1/3} - \left(1 - \frac{2}{9\nu}\right)}{\sqrt{\frac{2}{9\nu}}} \;\dot{\sim}\; \mathcal{N}(0, 1)$$
4. **Lag-1 Autocorrelation & Ljung–Box Portmanteau ([Bartlett, 1946](#bartlett1946autocorrelated); [Ljung & Box, 1978](#ljung1978lackoffit)):**
   - Flag linear serial dependence in draw summaries or model residuals when $|r_1| > 1.96/\sqrt{N}$, and run [Ljung & Box (1978)](#ljung1978lackoffit) $Q = n(n+2)\sum_{k=1}^{m}\frac{r_k^2}{n-k} \sim \chi^2_m$ jointly across lags $1\dots m$ to prevent multi-lag Type I error inflation.
5. **Multiple-Comparisons & Data-Snooping Control ([Cox, 1975](#cox1975datasplitting); [Benjamini & Hochberg, 1995](#benjamini1995fdr); [White, 2000](#white2000realitycheck); [Romano & Wolf, 2005](#romano2005stepwise)):**
   - Reserve an untouched chronological test split for confirmatory evaluation ([Cox, 1975](#cox1975datasplitting) — ~80% asymptotic efficiency when never re-tuned). When screening $M$ candidate strategies/filters simultaneously, apply Benjamini–Hochberg FDR control ([Benjamini & Hochberg, 1995](#benjamini1995fdr)) or bootstrap Reality Check FWER control ([White, 2000](#white2000realitycheck); [Romano & Wolf, 2005](#romano2005stepwise)).

---

## 4. Scalable Project Citation Standard (`docs/research/references.bib`)

To support scaling from tens to **thousands of citations** across `docs/research/` without duplication, broken links, or formatting drift, this project adopts the **BibTeX + Canonical Citekey** standard:

1. **Single Source of Truth:** All bibliographic entries live in [`docs/research/references.bib`](./references.bib) (standard BibTeX, natively supported by Pandoc, Quarto, LaTeX, Zotero, Obsidian, and Python `bibtexparser`/`citeproc`).
2. **Deterministic Citekey Format:** `<firstauthor_lastname><year><shortkeyword>` in lowercase ASCII (e.g., `clotfelter1993gamblers`, `polin2021patterns`, `wilson1931chisquare`). No spaces, accents, or punctuation.
3. **Mandatory Metadata Fields:** Every `.bib` entry must carry `author`, `title`, `year`, `urldate` (ISO `YYYY-MM-DD`), `keywords` (tagging `feature:*` and `jurisdiction:*`), `note` (peer-review status: `Peer-reviewed`, `Book / monograph`, `Technical report / preprint`, or `Press / institutional outreach`), plus `doi` / `url` whenever verified.
4. **Markdown Inline Usage:** In Markdown documents, cite using readable Author–Year links anchored to the document's `## References` list (e.g., `[Clotfelter & Cook, 1993](#clotfelter1993gamblers)`) or Pandoc syntax (`[@clotfelter1993gamblers]`) when exporting PDFs/HTML via `pandoc --citeproc --bibliography=docs/research/references.bib`.

---

## 5. References

- <a id="bartlett1946autocorrelated"></a>`bartlett1946autocorrelated` — Bartlett, M. S. (1946). On the theoretical specification and sampling properties of autocorrelated time-series. *Supplement to the Journal of the Royal Statistical Society*, 8(1), 27–41. *(Peer-reviewed)*
- <a id="benjamini1995fdr"></a>`benjamini1995fdr` — Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. *Journal of the Royal Statistical Society: Series B (Methodological)*, 57(1), 289–300. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x *(Peer-reviewed)*
- <a id="bergmeir2012crossvalidation"></a>`bergmeir2012crossvalidation` — Bergmeir, C., & Benítez, J. M. (2012). On the use of cross-validation for time series predictor evaluation. *Information Sciences*, 191, 192–213. *(Peer-reviewed)*
- <a id="box2015timeseries"></a>`box2015timeseries` — Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). *Time Series Analysis: Forecasting and Control* (5th ed.; 1st ed. Box & Jenkins, 1970, Holden-Day). John Wiley & Sons. ISBN 978-1118675021. *(Book / monograph)*
- <a id="canal2005chisquare"></a>`canal2005chisquare` — Canal, L. (2005). A normal approximation for the chi-square distribution. *Computational Statistics & Data Analysis*, 48(4), 803–808. *(Peer-reviewed)*
- <a id="chernoff1980massachusetts"></a>`chernoff1980massachusetts` — Chernoff, H. (1980). *An Analysis of the Massachusetts Numbers Game* (Technical Report No. 23). Department of Mathematics, Massachusetts Institute of Technology, Cambridge, MA. *(Technical report)*
- <a id="chernoff1981massachusetts"></a>`chernoff1981massachusetts` — Chernoff, H. (1981). How to beat the Massachusetts numbers game. *The Mathematical Intelligencer*, 3(4), 166–172. https://doi.org/10.1007/BF03022976 *(Peer-reviewed)*
- <a id="clotfelter1993gamblers"></a>`clotfelter1993gamblers` — Clotfelter, C. T., & Cook, P. J. (1993). Notes: The "gambler's fallacy" in lottery play. *Management Science*, 39(12), 1521–1525. https://doi.org/10.1287/mnsc.39.12.1521 *(Peer-reviewed)*
- <a id="cox1975datasplitting"></a>`cox1975datasplitting` — Cox, D. R. (1975). A note on data-splitting for the evaluation of significance levels. *Biometrika*, 62(2), 441–444. https://doi.org/10.1093/biomet/62.2.441 *(Peer-reviewed)*
- <a id="henze1998howtowinmore"></a>`henze1998howtowinmore` — Henze, N., & Riedwyl, H. (1998). *How to Win More: Strategies for Increasing a Lottery Win*. A K Peters / CRC Press. *(Book / monograph)*
- <a id="hyndman_fpp3"></a>`hyndman_fpp3` — Hyndman, R. J., & Athanasopoulos, G. *Forecasting: Principles and Practice* (3rd ed.). OTexts. https://otexts.com/fpp3/ *(Book / monograph)*
- <a id="impa_megasena"></a>`impa_megasena` — Instituto de Matemática Pura e Aplicada (IMPA). Mathematical outreach on Mega-Sena combinatorics, date biases, and prize splitting (M. Viana & R. Imbuzeiro). https://impa.br *(Institutional outreach / non-peer-reviewed; accessed 2026-11-27)*
- <a id="joe1993uniformity"></a>`joe1993uniformity` — Joe, H. (1993). Tests of uniformity for sets of lotto numbers. *Statistics & Probability Letters*, 16(3), 181–188. *(Peer-reviewed)*
- <a id="johnson2005univariate"></a>`johnson2005univariate` — Johnson, N. L., Kemp, A. W., & Kotz, S. (2005). *Univariate Discrete Distributions* (3rd ed., Ch. 6: Hypergeometric Distributions). *(Book / monograph)*
- <a id="kong2020judgment"></a>`kong2020judgment` — Kong, Q., Granic, G. D., Lambert, N. S., & Teo, C.-P. (2020). Judgment error in lottery play: When the hot hand meets the gambler's fallacy. *Management Science*, 66(2), 844–862. https://doi.org/10.1287/mnsc.2018.3233 *(Peer-reviewed)*
- <a id="ljung1978lackoffit"></a>`ljung1978lackoffit` — Ljung, G. M., & Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika*, 65(2), 297–303. *(Peer-reviewed)*
- <a id="moffitt2018buypot"></a>`moffitt2018buypot` — Moffitt, S. D., & Ziemba, W. T. (2018). Does it pay to buy the pot in the Canadian 6/49 lotto? Implications for lottery design. *arXiv / Wilmott*. https://doi.org/10.48550/arXiv.1801.02959 *(Preprint / later published in Wilmott)*
- <a id="polin2021patterns"></a>`polin2021patterns` — Polin, B. A., Ben Isaac, E., & Aharon, I. (2021). Patterns in manually selected numbers in the Israeli lottery. *Judgment and Decision Making*, 16(4), 1039–1059. https://doi.org/10.1017/S193029750000807X *(Peer-reviewed)*
- <a id="polin2023longitudinal"></a>`polin2023longitudinal` — Polin, B. A., & Benisaac, E. (2023). A longitudinal analysis of the hot hand and gambler's fallacy biases. *Judgment and Decision Making*. https://doi.org/10.1017/jdm.2023.23 *(Peer-reviewed)*
- <a id="romano2005stepwise"></a>`romano2005stepwise` — Romano, J. P., & Wolf, M. (2005). Stepwise multiple testing as formalized data snooping. *Econometrica*, 73(4), 1237–1282. https://doi.org/10.1111/j.1468-0262.2005.00615.x *(Peer-reviewed)*
- <a id="stern1989maxentropy"></a>`stern1989maxentropy` — Stern, H., & Cover, T. M. (1989). Maximum entropy and the lottery. *Journal of the American Statistical Association*, 84(408), 980–985. https://doi.org/10.2307/3314913 *(Peer-reviewed)*
- <a id="suetens2016predicting"></a>`suetens2016predicting` — Suetens, S., Galbo-Jørgensen, C. B., & Tyran, J.-R. (2016). Predicting lotto numbers: A natural experiment on the gambler's fallacy and the hot-hand fallacy. *Journal of the European Economic Association*, 14(3), 584–607. https://doi.org/10.1111/jeea.12147 *(Peer-reviewed)*
- <a id="tashman2000outofsample"></a>`tashman2000outofsample` — Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting*, 16(4), 437–450. *(Peer-reviewed)*
- <a id="terrell1994parimutuel"></a>`terrell1994parimutuel` — Terrell, D. (1994). A test of the gambler's fallacy: Evidence from pari-mutuel games. *Journal of Risk and Uncertainty*, 8(3), 309–317. https://doi.org/10.1007/BF01064047 *(Peer-reviewed)*
- <a id="white2000realitycheck"></a>`white2000realitycheck` — White, H. (2000). A reality check for data snooping. *Econometrica*, 68(5), 1097–1126. https://doi.org/10.1111/1468-0262.00152 *(Peer-reviewed)*
- <a id="wilson1931chisquare"></a>`wilson1931chisquare` — Wilson, E. B., & Hilferty, M. M. (1931). The distribution of chi-square. *Proceedings of the National Academy of Sciences of the United States of America*, 17(12), 684–688. https://doi.org/10.1073/pnas.17.12.684 *(Peer-reviewed)*
- <a id="ziemba1986drz"></a>`ziemba1986drz` — Ziemba, W. T., Brumelle, S. L., Gautier, A., & Schwartz, S. L. (1986). *Dr. Z's 6/49 Lotto Guidebook*. Dr. Z Investments, Los Angeles & Vancouver. *(Book / monograph)*
