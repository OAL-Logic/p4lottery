# Deep Recon — Dimension 1, Round 1: Academic Literature on Lottery Number-Choice Bias & Prize Sharing

**Accessed Date:** `2026-11-27` | **Search Budget Used:** 12/12 `search_web` calls | **Distinct Sources Cited:** 8

---

## 1. Study Cluster Synthesis

### Cluster 1: Ziemba, W. T. et al. — Canada Lotto 6/49
* **Verified Citations:**
  1. Ziemba, W. T., Brumelle, S. L., Gautier, A., & Schwartz, S. L. (June 1986). *Dr. Z's 6/49 Lotto Guidebook*. Los Angeles & Vancouver: Dr. Z Investments. (`book/monograph`; verified via `williamtziemba.com` and `nber.org`/`stanford.edu` citations).
  2. Moffitt, S. D., & Ziemba, W. T. (2018). *Does it Pay to Buy the Pot in the Canadian 6/49 Lotto? Implications for Lottery Design*. arXiv / *Wilmott*. DOI: `https://doi.org/10.48550/arXiv.1801.02959` (`technical-report/preprint`, later published in *Wilmott*).
  3. *Related primary reference surfaced*: Stern, H., & Cover, T. M. (1989). *Maximum Entropy and the Lottery*. *Journal of the American Statistical Association*, 84(408), 980–985. DOI: `https://doi.org/10.2307/3314913` (`peer-reviewed`).
* **Jurisdiction & Game:** Canada — Lotto 6/49 (6 numbers from 1–49; parimutuel prize pool).
* **Exact Quantitative Findings (accessed `2026-11-27`):**
  * **Unpopular numbers:** Ziemba et al. identified roughly **19 statistically unpopular numbers** in Canadian Lotto 6/49, including **1, 10, 20, 28, 29, 30, 32, 34, and almost all numbers above 38**, driven by crowd preference for calendar dates (1–31) and bet-slip visual/geometric patterns (`arxiv.org`, `https://doi.org/10.48550/arXiv.1801.02959`).
  * **Expected Value (EV) model:** Per-dollar expected return without a roll-over jackpot is modeled as:
    $$\text{Expected Return} \approx \$0.45 \times F_{i_1} F_{i_2} F_{i_3} F_{i_4} F_{i_5} F_{i_6}$$
    where **$\$0.45$** is the baseline payback per dollar (standard 45%–50% return) and $F_i = \frac{1/49}{p_i}$ is the ratio of uniform draw probability ($1/49$) to crowd selection probability $p_i$ (`arxiv.org`, `researchgate.net`).
  * **Payout dilution vs. multiplier:** Overbet popular combinations ($F_i < 1$) suffer severe prize splitting, sometimes yielding a **17% return share or lower**; unpopular combinations ($F_i > 1$) can yield 5/6 or 6/6 prizes **several times larger than average** (`arxiv.org`).
* **Caveats / Limitations / Replication Status:**
  * Restricting tickets solely to the 19 unpopular numbers produces extreme variance and long losing streaks requiring large bankrolls (`arxiv.org`).
  * Because baseline payback is ~45–50%, avoiding popular numbers alone does not reliably yield $EV > \$1.00$ without a **large roll-over jackpot** ("buying the pot") (`https://doi.org/10.48550/arXiv.1801.02959`).
  * **Learning effect:** Publishing unpopular-number lists caused player/syndicate adaptation, pulling unpopular numbers back toward the mean over time (`arxiv.org`).

---

### Cluster 2: Chernoff, H. (1980 / 1981) — Massachusetts Numbers Game
* **Verified Citations:**
  1. Chernoff, H. (late 1980). *An Analysis of the Massachusetts Numbers Game*. M.I.T. Technical Report (`technical-report/preprint`).
  2. Chernoff, H. (December 1981). *How to Beat the Massachusetts Numbers Game*. *The Mathematical Intelligencer*, Vol. 3, pp. 166–172. DOI: `https://doi.org/10.1007/BF03022976` (`peer-reviewed`).
* **Jurisdiction & Game:** United States (Massachusetts) — Massachusetts State Daily Numbers Game (parimutuel payout).
* **Exact Quantitative Findings (accessed `2026-11-27`):**
  * **House take:** State rake was roughly **40% to 50%** of the total betting pool (`https://doi.org/10.1007/BF03022976`, `semanticscholar.org`, `worldscientific.com`).
  * **Digit & date biases:** Players heavily favored personal dates (birthdays, anniversaries, calendar years such as 1976 or 1980) and systematically under-played specific trailing digits—notably numbers ending in **'0'** or **'9'** (`researchgate.net`, `kkuniyuk.com`).
  * **Expected gain:** Under parimutuel payouts, betting exclusively on neglected/unpopular numbers does not change draw probability but avoids prize sharing, yielding theoretical lists of underrepresented numbers with **positive expected value** (`https://doi.org/10.1007/BF03022976`, `arxiv.org`).
* **Caveats / Limitations / Replication Status:**
  * **Gambler's Ruin:** Despite theoretical positive EV, high variance combined with a 40%–50% state take demands an enormous bankroll to survive losing streaks (`semanticscholar.org`).
  * **Market efficiency / learning:** Once unpopular patterns become known, bettor adaptation erodes the edge (`arxiv.org`).

---

### Cluster 3: Polin, Ben Isaac, & Aharon (2021) — *Judgment and Decision Making* (Israel Lottery)
* **Verified Citation:**
  * Polin, B. A., Ben Isaac, E., & Aharon, I. (July 2021). *Patterns in manually selected numbers in the Israeli lottery*. *Judgment and Decision Making*, Vol. 16, Issue 4. DOI: `https://doi.org/10.1017/S193029750000807X` (`peer-reviewed`).
* **Jurisdiction & Game:** Israel — Israeli National Lottery (*Mifal HaPayis* / MhP betting form: main pool **1–37** arranged in 4 horizontal rows, plus a supplementary "power" number **1–7**).
* **Sample Size:** Over **800 million manually selected number choices** across **118 consecutive draws** (`cambridge.org`).
* **Exact Quantitative Findings (accessed `2026-11-27`):**
  * **Spatial / Row Popularity Gradient:** Uniform expected frequency = **2.7%** ($1/37$). Observed average per-number selection frequencies by horizontal row (`upenn.edu`, `cambridge.org`):
    * **Row 1 (Top):** **3.13%**
    * **Row 2:** **2.95%**
    * **Row 3:** **2.68%**
    * **Row 4 (Bottom):** **2.17%**
  * **Geometric Patterns (Diagonals & Verticals):** **0.9%** of analyzed combinations were geometric diagonal or vertical patterns, versus **0.009%** expected under uniform choice — a **100× over-representation** (`cambridge.org`).
  * **Jackpot Volume & Dilution Shift:** Each additional million in prize money generated roughly **33,000 extra manual guesses**. As guess volume rose for larger jackpots, popularity extremes flattened marginally (`cambridge.org`).
  * **Supplementary "Power" Number (1–7):** Distinct, strong preferences emerged across the 1–7 bonus pool (`cambridge.org`).

---

### Cluster 4: Brazilian Mega-Sena Evidence (Academic vs. Press/Institutional)
* **Peer-Reviewed Academic Status:** No peer-reviewed empirical paper publishing Caixa bet-slip choice microdata found in Round 1.
* **Institutional Outreach (`press/secondary`):** IMPA (`impa.br`, Marcelo Viana & Roberto Imbuzeiro) confirms Mega-Sena $C(60,6) = 50,063,860$ equiprobable combinations and warns that visual patterns or dates (1–31) inflate prize-splitting risk.
* **Brazilian Press (`press/secondary`):** `mundodasloterias.com.br` and `oantagonista.com.br` report higher winner counts when all 6 drawn numbers fall in 1–31; `bnldata.com.br`, `welovelotto.com`, `igamingbrazil.com` report cultural clustering on 7 and 13 and avoidance of consecutive clusters.
