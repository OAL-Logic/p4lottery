# 02. Skips, Frequency Groups, Pairs, Sums, and Reversed Strategies

Source pages: 11 pages from `saliu.com`, `forums.saliu.com`, and `software.saliu.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

- **Skips.** A skip is the number of draws that a number misses between two hits. A number that hit 24 draws ago and hit again in the last draw has a skip of 23. The pages build "systems" on skips.
- **Frequency groups.** The author sorts numbers into groups by how often they appeared, and builds a strategy on the groups.
- **Pairs and the "wonder grid".** Choose one favorite number. Then play only the numbers that most often appeared together with it. A page claims that the top tenth of the pairings holds a quarter of all the pair frequency of a number.
- **Sums and root sums.** Several pages show the distribution of ticket sums and propose to play inside a typical range. Related pages split numbers into odd or even and low or high.
- **Reversed strategies.** The idea is to remove combinations that match patterns that rarely win. The author calls this "LIE elimination". The patterns include pairs, skips, decades, and last digits.
- **Filters.** A filter is a restriction on the combinations that a program generates. One page explains the theory of filters and reduction. A later page calls the filter the keystone of every strategy.
- **Combining strategies.** One page explains how to cross-check and combine the output files of several strategies. It describes a utility for that task.

## What we can test

| Claim | Status in p4lottery |
|---|---|
| Overdue numbers (long skips) are due to hit | Tested. A walk-forward test of the numbers missing from the current cycle found no edge. Mega-Sena: $N$ = 2892, $z$ = -1.71. Lotofácil: $N$ = 3642, $z$ = +0.80. |
| The top pairings of a number predict its partners | Not tested here. `./p4lottery pair-analysis` can measure the pair counts. A test must use out-of-sample draws. |
| A ticket inside the typical sum range is better | The range keeps about 70% of all combinations. It selects typical tickets. It does not raise the chance of one ticket. |
| Reversed strategies avoid losing combinations | A rule that removes combinations cannot lower the chance of the combinations that stay. It also cannot raise it. |

## Claims to treat with care

- Many pages show results from the author's own software on past draws. Past success on data that tuned the rule is not evidence. Ask for out-of-sample tests, the sample size $N$, and a count of how many rules the author tried.
- A system that picks the best of many tried patterns finds false patterns. Correct for multiple comparisons.
- A filter changes the number of tickets. It can cut cost. It does not change the win probability of a ticket.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Skips and overdue numbers | `./p4lottery gap-forecast`, `./p4lottery draw-clock`, and `./p4lottery cycle` |
| Pairs and partners | `./p4lottery pair-analysis`, `./p4lottery synergy-map`, and `./p4lottery number-clique` |
| Sum, parity, and spread filters | The `sum_range`, `parity`, and `breadth` filters, and the tiered catalog (`./p4lottery docs filters`) |
| Combining several rules | The N-of-M fault-tolerant relaxer (`k_of_n` in `engine/modules/harmony.py`) |
| Diverse ticket sets | `./p4lottery multi-ticket` |
