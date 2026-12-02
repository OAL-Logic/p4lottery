# Divisibility Analysis

This view counts, for each draw, how many numbers are multiples of 3, 4, 5, 6, 7, 8, 9, and 10.

## Where to find it

- **Desktop**: Analysis tab, view "Divisibility Analysis". It replaces the older "multiple" and "divided" pages.

## What it computes

For each divisor $d$ from 3 to 10, the count of numbers $n$ in the draw with $n \bmod d = 0$. The table has one column for each divisor. The chart shows the mean count of each divisor over all draws.

**Example.** The ticket 04 11 23 35 48 59 gives these counts:

| ÷3 | ÷4 | ÷5 | ÷6 | ÷7 | ÷8 | ÷9 | ÷10 |
|---|---|---|---|---|---|---|---|
| 1 | 2 | 1 | 1 | 1 | 1 | 0 | 0 |

## The expected values

In a pool of $N$ numbers, $\lfloor N/d \rfloor$ are multiples of $d$. A draw of $k$ numbers holds on average $k \cdot \lfloor N/d \rfloor / N$ of them.

| Game | Multiples of 3 per draw, expected |
|---|---|
| Mega-Sena (6 of 60) | 2.000 |
| Lotofácil (15 of 25) | 4.800 |
| Quina (5 of 80) | 1.625 |

## How to read it

Compare the chart with these expected values, not with a fixed number. A mean close to the expected value is normal. A large gap needs a sample size and a test before you call it a pattern.

## Code

`desktop/src/tabs/analysis.py` and `get_multiples_count` in `engine/modules/filters/__init__.py`. The filter catalog has related algebraic filters (`./p4lottery docs filters --tier 3`).
