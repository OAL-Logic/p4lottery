# Unit Digit Analysis

The unit digit of a number is its last digit, $n \bmod 10$. This view studies the unit digits of a draw.

## Where to find it

- **Desktop**: Analysis tab, view "Unit Digit Analysis".

## What it computes

For each draw:

- **Unit sum**: the sum of the unit digits.
- **Distinct units**: the number of different unit digits.

The chart shows the histogram of unit sums. The table lists the unit sum and the distinct units of each draw.

**Example.** The ticket 04 11 23 35 48 59 has the unit digits 4, 1, 3, 5, 8, and 9. The unit sum is 30 and the distinct units are 6.

## How to read it

Two numbers with the same unit digit, such as 14 and 34, repeat a digit. A ticket with many repeated unit digits is unusual in shape. It has the same chance as any other ticket. A related filter family sits in the algebraic tier of the catalog (`./p4lottery docs filters --tier 3`).

## Code

`desktop/src/tabs/analysis.py` and `get_unit_metrics` in `engine/modules/filters/__init__.py`.
