# Locked Numbers

A locked number must appear in every ticket. In p4lottery this is a filter, not a chart.

## Where to find it

- **Filter**: `custom_locked_numbers` ("Locked Numbers"), tier 5, category "Set Assertion". Inspect it with `./p4lottery docs --filter custom_locked_numbers --ticket <numbers>`.
- **Command line**: `./p4lottery suggest <lottery> --key <numbers>` includes the numbers in every ticket. `./p4lottery wheel --mode key --keys <numbers>` builds a key wheel.

## What it computes

The filter passes a ticket when the locked set is a subset of the ticket. An empty locked set passes every ticket.

## How many tickets stay

If you lock $m$ numbers, a fraction $\binom{N-m}{k-m} / \binom{N}{k}$ of all tickets stays. In Mega-Sena, 2 locked numbers keep $\binom{58}{4} / \binom{60}{6}$ = 424,270 of 50,063,860 tickets, about 0.85%.

## How to read it

Locking numbers cuts the cost of a set of tickets. It does not raise the chance of a ticket. If a locked number is not drawn, none of the tickets can win the top prize.

## Code

`engine/modules/filters/tier5_custom.py` (`LockedNumbersFilter`).
