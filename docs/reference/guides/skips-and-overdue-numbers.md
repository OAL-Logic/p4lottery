# Skips and Overdue Numbers

A skip counts the draws between two appearances of a number. An overdue number is one whose current skip is long.

## Definitions

See the [skip statistics page](../manual/05-statistical-analysis/actual-skip.md) for the exact formulas.

- **Gap**: the draws between two appearances.
- **Current skip**: the draws since the last appearance.
- **Cycle**: a cycle closes when every number of the pool has appeared at least once. The numbers that have not appeared since the cycle started are the missing numbers.

## The exact chance

If draws are independent, the chance that a given number is in the next draw is $k / N$, whatever its skip. For Mega-Sena this is $6/60 = 10\%$ for every number, overdue or not. A long skip is not a debt that the next draw must pay.

## What we tested

`./p4lottery cycle <lottery> --draws W --evidence` runs a walk-forward test: before each draw, take the numbers that are missing from the cycle and count how often they appear in that draw.

| Game | Draws tested ($N$) | $z$ | Result |
|---|---|---|---|
| Mega-Sena | 2892 | -1.71 | No edge ($\lvert z \rvert < 1.96$) |
| Lotofácil | 3642 | +0.80 | No edge |

## What the cycle is good for

The cycle gives a rule to choose among equal tickets, for example "use the missing numbers". It does not raise the chance of a ticket. It can also help you build a set of tickets that cover many different numbers.

## Commands

`./p4lottery cycle`, `./p4lottery gap-forecast`, and `./p4lottery draw-clock`.
