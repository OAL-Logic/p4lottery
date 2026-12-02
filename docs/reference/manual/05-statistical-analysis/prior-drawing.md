# Prior Drawing Repeat Analysis

This view counts how many numbers of a draw also came out in the draw just before it.

## Where to find it

- **Desktop**: Analysis tab, view "Prior Drawing Repeat Analysis".
- **Filters**: the historical filters of the catalog (`./p4lottery docs filters --tier 4`).

## What it computes

For each pair of consecutive draws, the repeat count is the size of the intersection of the two sets of numbers. The first draw has no previous draw, so it has no repeat count. The chart shows how many draws repeated 0, 1, 2, and more numbers. The table lists the repeat count of each draw.

**Example.** The tickets 04 11 23 35 48 59 and 04 12 23 36 48 60 share 04, 23, and 48. The repeat count is 3.

## The expected value

If draws are independent, the repeat count follows a hypergeometric distribution with mean $k^2 / N$.

| Game | Expected repeats |
|---|---|
| Mega-Sena (6 of 60) | 0.600 |
| Lotofácil (15 of 25) | 9.000 |
| Quina (5 of 80) | 0.312 |

## How to read it

Compare the observed mean with $k^2 / N$. A mean close to this value agrees with independent draws. Do not read a single high repeat count as a signal for the next draw.

## Code

`desktop/src/tabs/analysis.py` and `get_repeated_count` in `engine/modules/patterns.py`.
