# Consecutive Groups Analysis

A run is a block of consecutive integers in a sorted ticket, such as 14 15 16. This view studies the runs of each draw.

## Where to find it

- **Desktop**: Analysis tab, view "Consecutive Groups Analysis".
- **Filters**: `no_consecutive` and `no_3_consecutive` in `engine/modules/harmony.py`.

## What it computes

For each draw, the helper reports:

- `max_successive`: the length of the longest run. It is 0 when no two numbers are consecutive.
- `groups`: the number of runs of two or more numbers.
- Counters for runs of 2, for runs of 3, and for runs of 4 or more.

The chart shows how many draws had a longest run of 0, 2, 3, and more. The table lists the longest run and the run groups of each draw.

**Examples.**

| Ticket | Longest run | Groups |
|---|---|---|
| 04 11 23 35 48 59 | 0 | 0 |
| 01 02 03 10 11 20 | 3 | 2 (one of 2, one of 3) |
| 01 02 03 04 05 06 | 6 | 1 (counted as 4 or more) |

## How to read it

Runs are common in dense games such as Lotofácil, where a draw takes 15 of 25 numbers. They are rarer in sparse games such as Mega-Sena. A ticket with a run has the same chance to win as any other ticket.

## Code

`desktop/src/tabs/analysis.py` and `get_successive_metrics` in `engine/modules/filters/__init__.py`.
