# Searching Past Drawings: Step by Step

This page walks through one search with `pattern-search`. For the options, see the [introduction](search-past-drawings-introduction.md).

## 1. Load the draws

```bash
./p4lottery fetch br/lotofacil
```

## 2. Run the search

```bash
./p4lottery pattern-search br/lotofacil --numbers 1,2,3,5,8,13 --top 3 --min-overlap 4
```

## 3. Read the table

The command scans every stored draw and prints the best matches. The columns are the draw id, the date, the overlap, and the matched numbers. The header says how many draws were scanned and how many reached the minimum overlap.

On 2026-12-01 this search scanned 3,842 Lotofácil draws. 2,076 of them held at least 4 of the 6 numbers. The best matches held all six.

## 4. Compare with chance

A Lotofácil draw takes 15 of 25 numbers. For a set of 6 numbers, the overlap with a draw is hypergeometric with mean $6 \cdot 15 / 25 = 3.6$.

| Overlap | Chance in one draw |
|---|---|
| 4 or more | 54.5% |
| 6 (all) | 2.83% |

In 3,842 draws, the expected count of draws with 4 or more is about 2,093. The observed 2,076 agrees with chance. About 109 draws are expected to hold all six numbers, so finding some full matches is normal.

## 5. Interpret the result

The command prints its own warning: a past overlap has no bearing on future draws. It is a lookup, not a forecast.

## Code

`engine/cli/commands/pattern_search.py`.
