# Wheeling in Practice

A wheel is a set of tickets built from a pool of numbers. This guide shows what a wheel gives you and what it costs.

## The notation

A wheel is a covering design $C(v, k, t, m)$:

- $v$ numbers in the pool,
- $k$ numbers on a ticket,
- a guarantee of a match of $t$ numbers,
- if at least $m$ winning numbers are inside the pool.

## Tickets and cost

A full wheel plays $\binom{v}{k}$ tickets.

| Pool $v$ | Tickets for $k = 6$ |
|---|---|
| 8 | 28 |
| 10 | 210 |
| 12 | 924 |

An abbreviated wheel plays fewer tickets and gives a weaker guarantee. A budget wheel fits the tickets to a money limit.

## What a wheel does to the chance

Any set of $m$ distinct tickets has a jackpot chance of exactly $m / \binom{N}{k}$. A full wheel of 12 numbers has 924 tickets. In Mega-Sena its jackpot chance is $924 / 50{,}063{,}860$, which is the chance of any 924 distinct tickets. The wheel does not beat 924 other tickets. It changes how the matches spread over your tickets.

## Checking a guarantee

A guarantee holds only under its condition on $m$. If you remove tickets from a wheel with a filter, the guarantee can break. Check a claim with the covering-design checker of the `lottery-combinatorics` skill. Do not trust a guarantee that does not name its condition.

## Commands

- `./p4lottery wheel <lottery> --pool <numbers> --mode full|key|abbreviated|budget`
- `./p4lottery wheel ... --test <winning numbers>` evaluates a wheel against a draw.
- `./p4lottery genetic-wheel` evolves a reduced wheel.
- `./p4lottery omni <lottery> --budget <amount>` fits a wheel to a budget.

See also [wheeling systems](../manual/04-wheeling-systems/how-to-use-ours-wheeling-systems.md).
