# Odd/Even and High/Low Balance

This view studies two splits of a draw: odd or even, and high or low. It replaces the older "odd-even" and "low-high" pages.

## Where to find it

- **Desktop**: Analysis tab, view "Odd/Even & High/Low Balance".
- **Filters**: `parity` (harmony filter) and the structural filters of the catalog (`./p4lottery docs filters --tier 1`).

## What it computes

- **Odd count**: the numbers with $n \bmod 2 \neq 0$. The even count is $k$ minus the odd count.
- **Low and high**: with a pool that ends at $M$, a number is low when $n \le \lfloor M / 2 \rfloor$. Otherwise it is high.

The chart has two bar groups: the number of draws with 0, 1, ..., $k$ odd numbers, and the same for high numbers. The table lists the odd, even, high, and low counts of each draw.

## The expected values

The count of odd numbers in a draw is hypergeometric. A pattern is common when many combinations have it.

| Game | Probability |
|---|---|
| Mega-Sena, 3 odd and 3 even | 0.3293 |
| Lotofácil, 7 odd and 8 even | 0.2599 |
| Lotofácil, 8 odd and 7 even | 0.3118 |

A filter that keeps only the common patterns 7:8 and 8:7 in Lotofácil keeps about 57% of all tickets.

## How to read it

The common pattern is common because more combinations have it. It is not more likely per ticket. A filter on this split removes tickets that were all equally likely. It cuts the number of tickets and the cost. It does not raise the chance of a ticket that stays.

## Code

`desktop/src/tabs/analysis.py`, `get_odd_count`, and `get_high_low_counts` in `engine/modules/filters/__init__.py`.
