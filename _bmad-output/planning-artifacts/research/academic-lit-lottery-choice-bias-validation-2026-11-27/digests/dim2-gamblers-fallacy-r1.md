# Deep Recon — Dimension 2, Round 1: Gambler's Fallacy & Recency Bias in Lottery Play

*Epistemic note: All citations, figures, and claims below are grounded strictly in `search_web` results retrieved during this run (10/10 queries used; 6 distinct peer-reviewed lottery studies cited). Any bibliographic or quantitative detail not explicitly returned in retrieved snippets is marked `[Not retrieved in Round 1]` and queued for Round 2.*

---

## 1. Study-by-Study Evidence Digest

### Study 1: Clotfelter & Cook (1993) — Seminal Daily Numbers Study
* **Bibliographic Citation:** Clotfelter, C. T., & Cook, P. J. (1993). "Notes: The 'Gambler's Fallacy' in Lottery Play." *Management Science*, Vol. 39, No. 12 (December 1993), pp. 1521–1525. *(Builds on their 1991 NBER working paper.)*
  * **DOI / Direct URL:** `[DOI not retrieved in Round 1]`; indexed via INFORMS (`informs.org`), Duke University (`duke.edu`), IDEAS/RePEc (`repec.org`), Cambridge Core (`cambridge.org`), ResearchGate (`researchgate.net`).
  * **Source Classification:** `peer-reviewed` (with 1991 NBER precursor as `working-paper/preprint`).
* **Jurisdiction & Game:** Maryland (USA) daily numbers game ("Pick 3", three-digit state lottery). **Fixed-payout** structure ($250 flat prize regardless of total betting volume on a number).
* **Sample Period:** Transactional betting data centered around **March–April 1988** (exact total draw count `[Not retrieved in Round 1]`).
* **Exact Quantitative Findings (Retrieved):**
  * **Immediate drop:** Wagers on a specific three-digit number drop sharply immediately after it is drawn as a winner. Retrieved summaries of the study and its working-paper/comparative evaluations report volume drops of **up to 36%** (and in some extended breakdowns/comparative models, **~36% to upwards of 40%**) immediately following a winning draw *(medium confidence — exact day-1/day-2/day-3 table values from Management Science were not retrieved verbatim)*.
  * **Recovery timeline:** Betting volume on the winning number gradually recovers to its baseline level over several months — specifically **roughly 84 days/draws**.
  * **Payout / EV implication:** Because Maryland Pick 3 offered a fixed payout regardless of how many bettors picked the number, avoiding recently drawn numbers did **not** alter expected value (EV). This cleanly isolated the psychological gambler's fallacy from strategic pari-mutuel incentives, while implying **zero EV gain** from contrarian play in fixed-odds games.
* **Caveats / Boundary Conditions:** Fixed-odds daily 3-digit game (single 3-digit selection, daily cadence); does not directly measure pari-mutuel crowd-sharing payoffs or multi-ball weekly lotto mechanics.

---

### Study 2: Terrell (1994) — Pari-Mutuel Replication & EV Implication
* **Bibliographic Citation:** Terrell, D. (1994). "A Test of the Gambler's Fallacy: Evidence from Pari-Mutuel Games." *Journal of Risk and Uncertainty*, Vol. 8, Issue 3, pp. 309–317.
  * **DOI / Direct URL:** `[DOI not retrieved in Round 1]`; indexed via IDEAS/RePEc (`repec.org`), Semantic Scholar (`semanticscholar.org`).
  * **Source Classification:** `peer-reviewed`.
* **Jurisdiction & Game:** New Jersey (USA) state lottery three-digit daily numbers game. **Pari-mutuel** payout structure (wagers are pooled; payout to a winning number is inversely proportional to total amount wagered on that number).
* **Sample Period:** `[Not retrieved in Round 1]`.
* **Exact Quantitative Findings (Retrieved):**
  * **Persistence in pari-mutuel games:** Betting volume on a winning number still drops sharply immediately after it wins, confirming the gambler's fallacy persists even when it is financially costly.
  * **EV / Payout effect:** Because pari-mutuel payouts are inversely related to total wagers on a number, crowd avoidance of recent winners creates an artificially low betting share and **higher expected payouts/returns** for contrarian bettors who select recently drawn numbers.
  * **Dampening vs. fixed-odds:** Players in New Jersey's pari-mutuel game were **less influenced** by the gambler's fallacy than players in fixed-payout systems (Clotfelter & Cook's Maryland game), indicating that financial payout feedback moderately mitigates—but does not eliminate—the bias.
  * *Exact % drop in NJ wagers and exact % EV/payout lift:* `[Not retrieved in Round 1]`.
* **Caveats / Boundary Conditions:** Daily 3-digit pari-mutuel game; financial incentives attenuate the magnitude of the crowd drop compared to fixed-odds games, so engine crowd-adjustment parameters cannot assume fixed-odds drop sizes apply unmodified to pari-mutuel games.

---

### Study 3: Suetens, Galbo-Jørgensen, & Tyran (2016) — Big-Pool Lotto (Gambler's Fallacy vs. Hot-Hand)
* **Bibliographic Citation:** Suetens, S., Galbo-Jørgensen, C. B., & Tyran, J.-R. (2016). "Predicting Lotto Numbers: A Natural Experiment on the Gambler’s Fallacy and the Hot-Hand Fallacy." *Journal of the European Economic Association*, Vol. 14, Issue 3, pp. 584–607.
  * **DOI / Direct URL:** `https://doi.org/10.1111/jeea.12147` (indexed via Tilburg University `tilburguniversity.edu`, IDEAS/RePEc `repec.org`, ResearchGate `researchgate.net`).
  * **Source Classification:** `peer-reviewed`.
* **Jurisdiction & Game:** Denmark — **Danish state lottery (Lotto)**, a big-pool weekly pari-mutuel lotto game, using a large-scale individual-level panel dataset tracking players over time.
* **Sample Period & Exact Magnitudes:** `[Exact sample years, pool size, and regression % coefficients not retrieved in Round 1]`.
* **Exact Quantitative Findings (Retrieved):**
  * **Dual-bias structure (horizon-dependent flip):** Among players who change their numbers, two opposite recency biases coexist:
    1. **Gambler's fallacy (lag-1 negative recency):** Players avoid numbers drawn in the immediately preceding week.
    2. **Hot-hand fallacy (multi-draw positive recency):** Players bet more heavily on numbers that appeared frequently over a slightly longer recent window (frequent past draws).
  * **Gender heterogeneity:** Male players are significantly less likely to pick numbers drawn in the previous week, whereas female players in the dataset did not exhibit a statistically significant reaction to the previous week's winning numbers in the same manner.
* **Caveats / Boundary Conditions:** Critical for engine design — in a big-pool lotto, **negative recency (gambler's fallacy) applies to lag-1 / immediate prior draw**, whereas **multi-draw frequency triggers positive recency (hot-hand chasing)**. A naive "always favor recent numbers" anti-recency filter could backfire if it selects multi-draw "hot" numbers that the crowd is actively chasing.

---

### Study 4: Polin & Benisaac (2023) — Longitudinal Granularity Split
* **Bibliographic Citation:** Polin, B. A., & Benisaac, E. (2023). "A longitudinal analysis of the hot hand and gambler's fallacy biases." *Judgment and Decision Making* (2023).
  * **DOI / Direct URL:** `[Volume/issue/pages/DOI not retrieved in Round 1]`; indexed via Cambridge University Press (`cambridge.org`) and Semantic Scholar (`semanticscholar.org`).
  * **Source Classification:** `peer-reviewed`.
* **Jurisdiction & Game:** Semiweekly lottery (`[exact country/matrix not retrieved in Round 1]`), analyzing **hundreds of millions of lottery entries across 118 consecutive semiweekly drawings**.
* **Exact Quantitative Findings (Retrieved):**
  * **Individual numbers:** Clear **gambler's fallacy** (avoidance) immediately after a number is drawn; longitudinally, this avoidance diminishes over time and the number is treated as increasingly "hot" (due/sought) as time passes until it is drawn again.
  * **Overall winning combinations:** Small, persistent **hot-hand bias** for full winning number combinations that diminishes gradually and remains detectable across years.
* **Caveats / Boundary Conditions:** Demonstrates a **granularity flip**: gambler's fallacy operates on *individual numbers* immediately post-draw, while a persistent hot-hand bias operates on *full winning combinations* (meaning re-betting the exact prior winning combination is actually *more* crowded, not less, due to hot-hand/copycat bettors).

---

### Study 5: Kong, Granic, Lambert, & Teo — Prize-Structure Boundary Condition
* **Bibliographic Citation:** Kong, Q., Granic, G., Lambert, N. S., & Teo, C.-P. `[Year/Vol/Issue/Pages/DOI not retrieved in Round 1]`. "Judgment Error in Lottery Play: When the Hot-Hand Meets the Gambler's Fallacy." *Management Science*.
  * **Source Classification:** `peer-reviewed`.
* **Jurisdiction & Game:** `[Exact game/jurisdiction not retrieved in Round 1]`.
* **Key Finding (Retrieved):** Shows that lottery players transition between or simultaneously exhibit the gambler's fallacy and the hot-hand fallacy depending on **prize structure** (specifically contrasting **single-prize vs. multiple-prize** games).

---

### Study 6: Wang, Potter van Loon, van den Assem, & van Dolder — Cross-Sectional Gambler's Fallacy
* **Bibliographic Citation:** Wang, T. V., Potter van Loon, R. J. D., van den Assem, M. J., & van Dolder, D. `[Year/Vol/Issue/Pages/DOI not retrieved in Round 1]`. "Number Preferences in Lotteries." *Judgment and Decision Making*.
  * **Source Classification:** `peer-reviewed`.
* **Jurisdiction & Game:** Large-scale proprietary lottery datasets (`[exact jurisdiction/game not retrieved in Round 1]`).
* **Key Finding (Retrieved):** Evaluates non-random number choices, heuristics, and representativeness biases, including **cross-sectional gambler's fallacy** (bias within a single ticket's number distribution, not just across sequential draws).

---

## 2. Structured Claims List

```json
[
  {
    "claim": "Clotfelter & Cook (1993), 'Notes: The Gambler's Fallacy in Lottery Play', was published in Management Science, Vol. 39, No. 12 (Dec 1993), pp. 1521-1525.",
    "source_url": "https://duke.edu",
    "publisher": "INFORMS (Management Science) / Duke University",
    "pub_date": "1993-12",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "citation-metadata"
  },
  {
    "claim": "Clotfelter & Cook (1993) analyzed Maryland daily numbers ('Pick 3', fixed-payout $250 flat prize) transactional data centered around March-April 1988, finding a sharp immediate drop in wagers on a winning 3-digit number right after it is drawn.",
    "source_url": "https://repec.org",
    "publisher": "eScholarship / Holy Cross / IDEAS-RePEc",
    "pub_date": "1993-12",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "empirical-finding"
  },
  {
    "claim": "In Clotfelter & Cook's Maryland Pick 3 analysis, betting volume on a winning number drops by up to ~36% (upwards of 40% in some comparative breakdowns) immediately after a win and gradually recovers to baseline over roughly 84 days/draws.",
    "source_url": "https://researchgate.net",
    "publisher": "ResearchGate / Cambridge University Press",
    "pub_date": "1993",
    "accessed": "2026-11-27",
    "confidence": "medium",
    "class": "empirical-finding"
  },
  {
    "claim": "Terrell (1994), 'A Test of the Gambler's Fallacy: Evidence from Pari-Mutuel Games', was published in Journal of Risk and Uncertainty, Vol. 8, Issue 3, pp. 309-317.",
    "source_url": "https://repec.org",
    "publisher": "Springer (Journal of Risk and Uncertainty) / IDEAS-RePEc",
    "pub_date": "1994",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "citation-metadata"
  },
  {
    "claim": "In New Jersey's pari-mutuel 3-digit daily numbers game, Terrell (1994) found that wagers on a winning number still drop sharply after it wins (increasing expected payouts for those who bet on it), but players are less influenced by the gambler's fallacy than in fixed-payout games.",
    "source_url": "https://repec.org",
    "publisher": "IDEAS-RePEc",
    "pub_date": "1994",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "empirical-finding"
  },
  {
    "claim": "Suetens, Galbo-Jørgensen, & Tyran (2016), 'Predicting Lotto Numbers: A Natural Experiment on the Gambler's Fallacy and the Hot-Hand Fallacy', was published in Journal of the European Economic Association, Vol. 14, Issue 3, pp. 584-607, DOI: 10.1111/jeea.12147.",
    "source_url": "https://doi.org/10.1111/jeea.12147",
    "publisher": "Oxford University Press / Wiley (JEEA)",
    "pub_date": "2016",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "citation-metadata"
  },
  {
    "claim": "In the Danish state lottery (Lotto), Suetens et al. (2016) found that players who change numbers exhibit the gambler's fallacy by avoiding numbers drawn in the immediately preceding week (driven significantly by men), while exhibiting the hot-hand fallacy by betting more heavily on numbers drawn frequently over a slightly longer recent window.",
    "source_url": "https://doi.org/10.1111/jeea.12147",
    "publisher": "IDEAS-RePEc / ResearchGate",
    "pub_date": "2016",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "empirical-finding"
  },
  {
    "claim": "Polin & Benisaac (2023), 'A longitudinal analysis of the hot hand and gambler's fallacy biases', published in Judgment and Decision Making, analyzed hundreds of millions of lottery entries across 118 consecutive semiweekly drawings, finding gambler's fallacy for individual numbers immediately after winning and a small persistent hot-hand bias for overall winning combinations.",
    "source_url": "https://cambridge.org",
    "publisher": "Cambridge University Press (Judgment and Decision Making)",
    "pub_date": "2023",
    "accessed": "2026-11-27",
    "confidence": "high",
    "class": "empirical-finding"
  }
]
```
