---
name: lottery-combinatorics
description: Verifies and bounds covering designs and wheel math for any lottery game. Use when developing or reviewing engine/wheels, checking a wheel guarantee, computing odds or coverage bounds, or when the user says "verify wheel", "covering design", "Schönheim bound" or "is this guarantee real".
---

# lottery-combinatorics

## Overview

This skill holds the combinatorial checks for wheel work. It does not generate tickets. Use `lottery-wheel` for generation and `./p4lottery` for all user-facing features.

## Definitions

- A covering design $C(v,k,t)$ is a set of $k$-subsets (blocks) of a $v$-set. Every $t$-subset must lie in at least one block.
- Lottery meaning: pool size $v$, ticket size $k$, guarantee tier $t$.
- Guarantee: if at least $t$ drawn numbers lie in the pool, at least one ticket matches $t$ of them.
- Stated limit: the guarantee needs $t \le m$ drawn numbers inside the pool. It says nothing about how likely that event is.

## Mathematical properties (exact)

- Number of $t$-subsets to cover: $\binom{v}{t}$.
- Blocks needed: $\ge \binom{v}{t} / \binom{k}{t}$ (counting bound).
- Schönheim lower bound: $L(v,k,t) = \lceil \frac{v}{k} L(v-1,k-1,t-1) \rceil$, with $L(v,k,0)=1$.
- Any valid cover with fewer blocks than $L(v,k,t)$ is wrong.
- Full wheel: $\binom{v}{k}$ blocks. It always covers every $t \le k$.
- Optimal sizes are not known for most $(v,k,t)$. Greedy results are upper bounds only.

## Verification workflow

1. Take the blocks as 0-indexed positions in the sorted pool. Map back to numbers only at the end.
2. Run the checker:
   `PYTHONPATH=. python3 .agents/skills/lottery-combinatorics/scripts/verify_cover.py --known`
   `python3 .agents/skills/lottery-combinatorics/scripts/verify_cover.py --v V --k K --t T --file blocks.json`
3. Read the output. It lists block count, the Schönheim bound, uncovered $t$-subsets, and OK or FAIL.
4. Never print "100% guarantee" in a report unless step 2 returned OK for that design.
5. Check $\binom{v}{t}$ before an exhaustive check. Above about $10^7$ subsets, sample and say so.

## Game-agnostic validation bar

Test every wheel change on three archetypes. Use the `DrawRules` values, not literals.

| Archetype | Example | Check |
|---|---|---|
| Sparse single pool | Mega-Sena 6/60 | small $v$ sub-pool, small $t$ |
| High-density pool | Lotofácil 15/25 | $k$ close to $v$, large blocks |
| Pool plus bonus | Powerball 5/69+1/26 | main pool only, bonus handled separately |

Also test a zero-indexed pool (Lotomania 00-99) to confirm no 1-based assumption.

## Strategy and evaluation rules

- A wheel changes the ticket pattern. It does not change the probability of any single draw.
- Expected return per ticket stays fixed for a fair game. State this in every strategy report.
- Report sample size $N$ for any backtest. Claim no edge without significant out-of-sample evidence.
- Use `sympy` for exact binomial identities and `networkx` only for graph-shaped constraints.

## Fixed issue (2026-12-01)

`KNOWN_MINIMAL_COVERS` in `engine/wheels/budget_wheel.py` held two invalid entries, (8,6,4) and (9,6,4). They left $t$-subsets uncovered and had fewer blocks than the Schönheim bound. `WheelEngine` set `is_100_percent = True` without a check.

Both entries are rebuilt with an exact MILP (`scipy.optimize.milp`, HiGHS). Proven optimal sizes: $C(8,6,4)=7$ and $C(9,6,4)=12$. The Schönheim bound for $C(9,6,4)$ is 11, so it is not always tight. `tests/test_known_covers.py` checks every table entry.

To add a new entry: build the set-cover MILP (one binary variable per $k$-subset, one constraint per $t$-subset), solve, then run `verify_cover.py`. This is practical while $\binom{v}{k}$ stays below about $10^4$.
