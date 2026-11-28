# Deep Recon Academic Literature Digest — Dimension 3, Round 1
**Scope:** Statistical Validation Stack for Lottery / Random-Draw Engines  
**Search Budget Used:** 12 `search_web` calls (strictly external literature; zero local files accessed).

---

## 1. Method-by-Method Literature Synthesis

### 1.1 Walk-Forward Validation (Rolling / Expanding Origin Cross-Validation)
- **Tashman, L. J. (2000).** "Out-of-sample tests of forecasting accuracy: an analysis and review." *International Journal of Forecasting*, Vol. 16, Issue 4, pp. 437–450. (`peer-reviewed`)
- **Bergmeir, C., & Benítez, J. M. (2012).** "On the use of cross-validation for time series predictor evaluation." *Information Sciences*, Vol. 191, pp. 192–213. (`peer-reviewed`)
- **Hyndman, R. J., & Athanasopoulos, G.** *Forecasting: Principles and Practice* (3rd ed., FPP3). OTexts (`otexts.com`). (`textbook/monograph`)
- **Key Points:** Rolling-origin (expanding-window) CV enforces strict causal ordering (preventing look-ahead leakage from shuffled $k$-fold CV), avoids tail-end vulnerability of a single OOS split, and requires full coefficient recalibration at each rolling origin (Tashman 2000).

### 1.2 Hypergeometric Distribution for Lottery Hit Probabilities & Hit Variance
- **Henze, N., & Riedwyl, H. (1998).** *How to Win More: Strategies for Increasing a Lottery Win*. A K Peters / CRC Press. (`textbook/monograph`)
- **Johnson, N. L., Kemp, A. W., & Kotz, S. (2005).** *Univariate Discrete Distributions* (3rd ed.), Chapter 6 ("Hypergeometric Distributions"). (`textbook/monograph`)
- **Exact Formulas:**
  - $P(X = x) = \frac{\binom{k}{x}\binom{N - k}{k - x}}{\binom{N}{k}}$
  - $\operatorname{Var}(X) = n\left(\frac{D}{N}\right)\left(1 - \frac{D}{N}\right)\left(\frac{N - n}{N - 1}\right) = \frac{k^2(N - k)^2}{N^2(N - 1)}$ for symmetric $k$-from-$N$.
  - Omitting the finite-population correction $\frac{N-n}{N-1}$ severely overestimates variance in high-density lotteries (e.g., 15/25 where FPC = 10/24 = 0.417).

### 1.3 Chi-Squared Goodness-of-Fit Test with Wilson–Hilferty (1931) Cube-Root Approximation
- **Wilson, E. B., & Hilferty, M. M. (1931).** "The Distribution of Chi-Square." *PNAS*, Vol. 17, Issue 12, pp. 684–688. DOI: `10.1073/pnas.17.12.684`. (`peer-reviewed`)
- **Exact Formula:** For $X \sim \chi^2_\nu$, $(X/\nu)^{1/3} \approx \mathcal{N}\!\left(1 - \frac{2}{9\nu},\; \frac{2}{9\nu}\right)$, so:
  $$Z = \frac{(X/\nu)^{1/3} - (1 - \frac{2}{9\nu})}{\sqrt{\frac{2}{9\nu}}}$$

### 1.4 Lag-1 Autocorrelation with $\pm 1.96/\sqrt{N}$ Confidence Band & Ljung–Box Extension
- **Bartlett, M. S. (1946).** "On the Theoretical Specification and Sampling Properties of Autocorrelated Time-Series." *Supplement to the Journal of the Royal Statistical Society*, Vol. 8, No. 1, pp. 27–41. (`peer-reviewed`)
- **Ljung, G. M., & Box, G. E. P. (1978).** "On a Measure of Lack of Fit in Time Series Models." *Biometrika*, Vol. 65, No. 2, pp. 297–303. (`peer-reviewed`)
- **Exact Formulas:** Under white noise ($\rho_k = 0$), Bartlett's asymptotic variance simplifies to $\operatorname{Var}(r_k) \approx 1/N$, giving two-sided 95% bounds $\pm 1.96/\sqrt{N}$. Joint multi-lag testing uses Ljung–Box $Q = n(n+2)\sum_{k=1}^m \frac{r_k^2}{n-k} \sim \chi^2_m$.

### 1.5 Multiple Comparisons Correction via Train/Test (Sample-Splitting) Validation
- **Cox, D. R. (1975).** "A note on data-splitting for the evaluation of significance levels." *Biometrika*. (`peer-reviewed`) — restores valid post-selection Type I error control with ~80% asymptotic efficiency in normal means; flags split-randomness and adaptive overfitting risks.
- **White, H. (2000).** "A Reality Check for Data Snooping." *Econometrica*. (`peer-reviewed`) — bootstrap FWER control over the maximum performance statistic across candidate strategies.
- **Benjamini, Y., & Hochberg, Y. (1995).** *JRSS-B*. (`peer-reviewed`) — stepwise FDR control with higher power than Bonferroni.
