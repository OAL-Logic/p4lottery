# Deep Recon Academic Literature — Dimension 3, Round 2 Digest (Gap-Fill & Verification)

All items below are strictly grounded in `search_web` results retrieved this run (8 calls). Unretrieved details are explicitly marked **Not found**.

---

## 1. Verified Bibliographic Metadata

1. **Cox, D. R. (1975).** "A note on data-splitting for the evaluation of significance levels." *Biometrika*, Vol. 62, Issue 2, pp. 441–444. DOI: `10.1093/biomet/62.2.441` — https://doi.org/10.1093/biomet/62.2.441
2. **White, H. (2000).** "A Reality Check for Data Snooping." *Econometrica*, Vol. 68, No. 5, pp. 1097–1126. DOI: `10.1111/1468-0262.00152` — https://doi.org/10.1111/1468-0262.00152
3. **Benjamini, Y., & Hochberg, Y. (1995).** "Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing." *Journal of the Royal Statistical Society: Series B (Methodological)*, Vol. 57, No. 1, pp. 289–300. DOI: `10.1111/j.2517-6161.1995.tb02031.x` — https://doi.org/10.1111/j.2517-6161.1995.tb02031.x
4. **Romano, J. P., & Wolf, M. (2005).** "Stepwise Multiple Testing as Formalized Data Snooping." *Econometrica*, Vol. 73, No. 4, pp. 1237–1282. DOI: `10.1111/j.1468-0262.2005.00615.x` — https://doi.org/10.1111/j.1468-0262.2005.00615.x
5. **Box, G. E. P., & Jenkins, G. M. (1970).** *Time Series Analysis: Forecasting and Control*. Holden-Day.
6. **Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015).** *Time Series Analysis: Forecasting and Control* (5th ed.). John Wiley & Sons, August 2015, 720 pp. Print ISBN-13: `978-1118675021`.

---

## 2. Wilson–Hilferty (1931) Cube-Root Normal Approximation & Accuracy
- **Primary citation:** Wilson, E. B., & Hilferty, M. M. (1931). "The Distribution of Chi-Square." *PNAS*, Vol. 17, No. 12, pp. 684–688. DOI: `10.1073/pnas.17.12.684`.
- Reduces skewness to $O(n^{-1})$ and outperforms Fisher's square-root transformation ($\sqrt{2X} - \sqrt{2n-1}$); accurate down to small degrees of freedom ($n \approx 3\text{–}5$), with extreme tails requiring specialized adjustment.
- **Comparative evaluation:** Canal, L. (2005). "A Normal Approximation for the Chi-Square Distribution." *Computational Statistics & Data Analysis*, Vol. 48, Issue 4, pp. 803–808.
- Exact decimal max error bounds: **Not found** verbatim in retrieved snippets.

---

## 3. Without-Replacement $\chi^2$ Correction for Lottery Ball-Frequency Uniformity
- **Primary citation:** **Joe, H. (1993).** "Tests of uniformity for sets of lotto numbers." *Statistics & Probability Letters*, Vol. 16, Issue 3, pp. 181–188. (DOI: Not found in retrieved snippets.)
- **Finite-population scaling factor verified:** In a $k$-from-$N$ lottery drawn without replacement, multiplying the standard Pearson $\chi^2 = \sum (O_i - E_i)^2 / E_i$ by $\frac{N-1}{N-k}$ (accounting for the variance reduction factor $\frac{N-k}{N-1}$) aligns the asymptotic null distribution with $\chi^2_{N-1}$.
