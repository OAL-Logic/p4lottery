# Bolão Opportunity Analysis User Guide (`p4lottery bolao`)

This guide explains how to evaluate official Caixa Econômica Federal syndicates (Bolões) with `./p4lottery bolao`. Use this workflow for Mega da Virada, regular Mega-Sena, Lotofácil, Quina, Dupla Sena, and +Milionária.

For full historical tables and statistical proofs, read [bolao-mega-da-virada-opportunities.md](../../reports/br/studies/bolao-mega-da-virada-opportunities.md).

---

## 1. Scientific Scope and Limits

This tool separates mathematical facts, empirical measurements, and practical heuristics:

- **Mathematical property:** A bolão never increases expected value (EV) per real over a zero-fee direct bet. By linearity of expectation, a multiple bet of $n$ numbers yields the exact gross EV of $C(n, 6)$ single bets. Any retailer service fee $f > 0$ reduces net EV by the fee drag $\frac{f}{1+f}$.
- **Empirical result:** Across all $N = 17$ Mega da Virada editions in `data/lottery.db` (Draws 1140–2955, 2009–2025/26), zero draws produced a solo winner. Drawn counts of numbers $\le 31$ correlate positively with Quadra winner crowding in Mega da Virada ($\rho = +0.740, p = 0.0007$) and regular Mega-Sena ($N = 785$, $\rho = +0.569, p = 2.05 \times 10^{-68}$).
- **Heuristic:** Ranking candidate bolões by low fee, unique combinations, structure fit, and anti-crowding scores reduces fee waste and prize splitting. These heuristics never change raw draw probabilities.

Five objective criteria define a mathematically sound Bolão da Mega da Virada candidate:

1. **Low service fee:** Select fees well below Caixa's 35% online cap to keep efficiency near `1.000`.
2. **Zero duplicate combinations:** Verify that multi-bet bolões hold 100% distinct 6-number subsets.
3. **Budget-matched variance:** Use quotas to access high-$n$ multiple bets (such as `1×15`) without paying the full ticket price.
4. **Low crowding exposure:** Favor number sets with fewer calendar dates ($\le 31$) and no arithmetic patterns.
5. **Realistic EV check:** Compare the current jackpot and sales volume against cross-draw benchmarks before committing budget.

---

## 2. Human-in-the-Loop and Privacy Safeguards

The `p4lottery bolao` workflow follows strict repository safety and privacy rules:

- **Visible interactive browser:** `p4lottery bolao capture` launches a visible Playwright window (`headless=False`) with a local profile directory.
- **No autonomous bypasses:** The tool never bypasses login walls, never solves CAPTCHAs, and never executes payments. You log in manually and complete any purchase yourself.
- **Local-only captures:** Save raw capture files under `.scratch/` or `*.local.json` paths that Git ignores.
- **Zero PII in tracked files:** Never commit personal names, CPF numbers, account identifiers, or private retailer receipts.

---

## 3. Canonical CLI Workflow (`./p4lottery bolao`)

The canonical CLI exposes four subcommands under `./p4lottery bolao`.

### 3.1 Capture Live Bolão Cards (`bolao capture`)

Use `capture` to inspect available bolões passively on the Caixa Loterias portal with Playwright.

1. Start a passive capture session for Mega da Virada or another Caixa game:
   ```bash
   ./p4lottery bolao capture --game br/mega-sena --special \
     --profile-dir .scratch/browser_session \
     --out .scratch/virada_capture.local.json
   ```
2. Complete login and any anti-bot verification manually in the visible browser window.
3. Navigate to the Bolão tab in the browser, browse pages, and open bolão details you want to inspect.
4. Close the browser window (or create the `STOP` file in the capture folder) to finish and save the JSON capture.
5. Repeat Step 1 with `--game br/lotofacil`, `--game br/quina`, or `--game br/dupla-sena` to capture other games.

The command reads only public card metadata from the rendered page. It does not click checkout buttons or submit transactions.

### 3.2 Rank Captured Bolões (`bolao rank`)

Use `rank` to score and filter a local capture file by exact mathematical and empirical metrics.

```bash
# Rank captured Mega da Virada bolões by net efficiency and anti-crowding score
./p4lottery bolao rank .scratch/virada_capture.local.json \
  --game br/mega-sena \
  --max-fee 0.20 \
  --min-numbers 8 \
  --max-quota-price 420 \
  --require-unique-combos

# Filter by retailer name or city (generic mock values shown)
./p4lottery bolao rank .scratch/virada_capture.local.json \
  --retailer "TREVO DA SORTE" \
  --city "EXAMPLE_CITY" \
  --top 15
```

The `rank` command computes five core metrics for every candidate card:

- **Efficiency ($\frac{1}{1+f}$):** Fraction of your quota payment that buys actual ticket face value.
- **Fee drag ($\frac{f}{1+f}$):** Immediate percentage loss paid to the retailer markup.
- **Unique combination ratio:** Share of distinct base combinations across all tickets inside a multi-bet bolão.
- **Cascade EV and $P(\text{any prize})$:** Exact hypergeometric hit probability and multi-tier cascade payout multipliers.
- **Anti-crowding score:** Penalty for birthday clustering ($\le 31$), consecutive runs, and publicized frequent-number lists.

### 3.3 Run Cross-Draw Benchmarks (`bolao benchmark`)

Use `benchmark` to compare Mega da Virada against regular Mega-Sena and other Caixa games using `data/lottery.db`.

```bash
# Compare Mega da Virada against regular Mega-Sena and cross-game archetypes
./p4lottery bolao benchmark --db data/lottery.db --game br/mega-sena

# Evaluate a projected Mega da Virada pool and sales volume
./p4lottery bolao benchmark --db data/lottery.db \
  --game br/mega-sena \
  --jackpot 1000000000 \
  --volume-combos 500000000 \
  --fee 0.10
```

The `benchmark` command reads `data/lottery.db` in read-only mode. It reports historical or reference tier payouts, fee efficiency, $P(\text{any prize})$, and direct versus bolão ROI across games. See the empirical study for full rollover rates and winner-split distributions.

### 3.4 Generate a Read-Only DevTools Snippet (`bolao devtools`)

Use `devtools` when you prefer to inspect bolão cards directly inside Chrome DevTools without running Playwright.

```bash
# Print a read-only JavaScript inspection snippet for Chrome DevTools
./p4lottery bolao devtools --game br/mega-sena --min-numbers 8

# Write the snippet to an ignored scratch file
./p4lottery bolao devtools --game br/mega-sena --out .scratch/bolao_inspect.local.js
```

1. Open the Caixa Bolão page in your regular browser and log in manually.
2. Open Chrome DevTools (`F12`) and select the Console tab.
3. Paste the snippet and run `inspectCaixaBoloes()` to list fee efficiency, combination counts, and quota odds in a table.
4. Run `copy(JSON.stringify(window.__lastBolaoExport, null, 2))` and save it as `.scratch/virada_capture.local.json` for `./p4lottery bolao rank`.

---

## 4. Reference Tables: Fees and Bolão Structures

### 4.1 Service Fee Drag and Efficiency (Mega-Sena Base = R$ 6.00)

Caixa caps online bolão service fees at 35%. Many online listings charge the full cap.

| Service Fee ($f$) | Efficiency ($\frac{1}{1+f}$) | Fee Drag ($\frac{f}{1+f}$) | Effective Cost / Combo | `1×15` Quota (100q) |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 1.0000 (100.0%) | 0.0% | R$ 6.00 | R$ 300.30 |
| 10% | 0.9091 (90.9%) | 9.1% | R$ 6.60 | R$ 330.33 |
| 20% | 0.8333 (83.3%) | 16.7% | R$ 7.20 | R$ 360.36 |
| 35% (cap) | 0.7407 (74.1%) | 25.9% | R$ 8.10 | R$ 405.40 |

Switching from a 35% fee to a 10% fee raises real purchasing power by 22.7% with zero statistical risk.

### 4.2 Exact Mega da Virada Bolão Structures (Base = R$ 6.00)

All single-bet probabilities below come from the exact hypergeometric distribution over $\binom{60}{6} = 50,063,860$ combinations.

| Structure | Combos | Face Value | Typical Quotas | $P(\text{Sena})$ | $P(\text{Any} \ge 4)$ | 4-Hit Cascade | 5-Hit Cascade |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `1×8` | 28 | R$ 168 | 10 | 1 in 1,787,995 | 0.191% | 6 Quadras | 3 Quinas + 15 Quadras |
| `10×7` (disjoint) | 70 | R$ 420 | 20 | 1 in 715,198 | 0.981% | 3 Quadras/bet | 2 Quinas + 5 Quadras |
| `1×10` | 210 | R$ 1,260 | 25 | 1 in 238,399 | 0.539% | 15 Quadras | 5 Quinas + 50 Quadras |
| `1×12` | 924 | R$ 5,544 | 50 | 1 in 54,182 | 1.193% | 28 Quadras | 7 Quinas + 105 Quadras |
| `1×15` | 5,005 | R$ 30,030 | 100 | 1 in 10,003 | 2.979% | 55 Quadras | 10 Quinas + 225 Quadras |

Notice that `10×7` yields a higher $P(\text{any} \ge 4)$ than `1×10` despite holding one-third as many combinations. A `1×10` bet concentrates combinations into larger cascade bursts, while disjoint `10×7` spreads coverage across more draw outcomes.

---

## 5. Cross-Draw Comparison Summary

Use `./p4lottery bolao benchmark` to compare Mega da Virada against other Caixa games before allocating budget:

- **Regular Mega-Sena rollovers:** Across the last 200 regular draws (Draws 2811–3012), 85.5% rolled over. Among winning draws, 89.7% paid a solo winner. Draw 2979 (R$ 158.0M pool, 20.7M combos) gave `-45.4%` uniform EV, beating Draw 2955 (`-61.4%`, 508.7M combos).
- **Lotofácil and Lotofácil da Independência:** High-density `15/25` rules give a single bet $P(\text{any} \ge 11) = 10.59\%$ and a `1×18` bolão $P(\text{any}) = 60.14\%$. Fixed lower tiers (11, 12, and 13 hits) return frequent cash rebates, and birthday bias does not exist because the pool stops at 25.
- **Quina and Quina de São João:** Sparse `5/80` rules cost R$ 3.00 per base bet with $P(5) = 1\text{ in }24,040,016$. Because 61.25% of numbers exceed 31, anti-crowding selection has a wide pool above calendar dates.
- **Dupla Sena:** Each R$ 3.00 ticket enters two independent `6/50` draws, yielding $P(6\text{ in either}) = 1\text{ in }7,945,350$ and $P(\text{any} \ge 3) = 3.49\%$.
- **+Milionária:** Each R$ 6.00 bet picks `6/50` plus `2/6` trevos across 10 prize tiers ($P(\text{any}) = 8.78\%$), while top-tier odds reach $1\text{ in }238,360,500$.

---

## 6. Practical Decision Checklist

Run this five-step checklist before buying any bolão quota:

1. **Check the fee first:** Reject 35%-fee listings when lower-fee bolões or a zero-fee private syndicate exist.
2. **Audit multi-bet overlap:** Run `bolao rank --require-unique-combos` to eliminate hidden duplicate combinations.
3. **Adjust cascade expectations:** In Draw 2955, Sena absorbed 90.6% of payouts. Quadra fell to R$ 216.76, so 4-hit cascades rarely refund a `1×15` quota.
4. **Filter out calendar crowding:** Prefer candidate bolões with strong representation in `32–60` and no obvious sequences.
5. **Enforce a hard entertainment cap:** Treat every bolão purchase as a negative-EV entertainment expense unless `bolao benchmark` verifies a breakeven jackpot after fees and sharing.
