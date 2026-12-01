# Filters in Practice

A filter removes tickets. This guide shows what that buys you and what it does not.

## What a filter does

Every combination of a lottery has the same chance. A filter removes some combinations by a rule. The chance of each remaining ticket stays the same. A filter helps in two ways:

- It cuts the number of tickets, and so the cost of a set.
- It avoids tickets of a shape that you do not want, for example a ticket made only of low numbers.

## A worked example

In Lotofácil, a draw takes 15 of 25 numbers. The count of odd numbers is hypergeometric. A filter that keeps 7 or 8 odd numbers keeps 0.2599 + 0.3118 = 57.2% of all tickets. It removes 42.8%. It does not make a kept ticket more likely.

In Mega-Sena, the sum of a draw has a mean of 183. Its standard deviation is about 41. A band of ±1.04 standard deviations keeps about 70% of all combinations.

## The steps

1. Pick filters from the catalog (`./p4lottery docs filters`). See [the filter system](../manual/06-filtering-system/base-filters.md).
2. Test a ticket (`./p4lottery docs --filter <id> --ticket <numbers>`).
3. Watch what each filter removes (`./p4lottery filter-funnel`).
4. Generate with the filters (`./p4lottery suggest --filters a,b,c`).

## Cautions

- **Fitted ranges.** A range that you set from past draws describes the past. Test it on later draws.
- **Too many filters.** A strict chain can remove every ticket. In the funnel example of the manual, 924 combinations fall to 0.
- **Tolerance.** `--k-of-n` accepts a ticket when K of N filters pass. It limits the damage of one bad range.
- **Sets of your own.** The tier-5 filters `custom_exclude_set`, `custom_include_at_least_one`, and `custom_locked_numbers` take numbers that you choose.

## Related pages

[Historical and custom filters](../manual/06-filtering-system/advanced-filters.md), [using filters step by step](../manual/06-filtering-system/how-to-use-lottery-software-filters-to-filtered-out-bad-combinations.md), and the full [filter reference](../../filters/LOTTERY_FILTERS_REFERENCE.md).
