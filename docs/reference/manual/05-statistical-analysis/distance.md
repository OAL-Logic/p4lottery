# Distance Analysis

This view measures how a draw spreads over the pool.

## Where to find it

- **Desktop**: Analysis tab, view "Distance Analysis".

## What it computes

Sort the numbers of a draw. Then:

- **Spread** (first-last distance): the last number minus the first number.
- **Adjacent gaps**: the differences between neighbors in the sorted list.
- **Maximum, minimum, and mean gap**, and the count of different gaps.

The chart shows the histogram of spreads over all draws. The table lists the spread and the largest adjacent gap of each draw.

**Example.** The ticket 04 11 23 35 48 59 has a spread of 55. Its gaps are 7, 12, 12, 13, and 11. The maximum gap is 13, the minimum is 7, the mean is 11.0, and 4 different gaps occur.

## How to read it

A small spread means that the numbers sit close together. A large maximum gap means that a wide part of the pool is empty. For a random draw, the spread is usually large: the first number tends to be low and the last tends to be high. A ticket with a very small spread is unusual in shape. It still has the same chance as any other ticket.

## Code

`desktop/src/tabs/analysis.py` and `get_distance_metrics` in `engine/modules/filters/__init__.py`. The positional filters of the catalog use related gaps (`./p4lottery docs filters --tier 2`).
