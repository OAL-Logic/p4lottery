# The Filter System: Tiers and Catalog

A filter is a rule that a ticket passes or fails. The engine holds 121 filters in five tiers.

## The tiers

| Tier | Theme | Filters |
|---|---|---|
| 1 | Structural and parity | 25 |
| 2 | Positional, gaps, and dispersion | 24 |
| 3 | Algebraic, modular, and digit sum | 32 |
| 4 | Historical, empirical, and co-occurrence | 19 |
| 5 | Custom, spatial, and graph-theoretic | 21 |

## Find and inspect a filter

```bash
./p4lottery docs filters                 # the whole catalog
./p4lottery docs filters --tier 2        # one tier
./p4lottery docs --filter structural_ac_value --ticket 4,11,23,35,48,59
```

Examples of ids: `structural_ac_value`, `structural_birthday_bias`, `positional_gap_1_2`, `positional_quadrant_balance`, `algebraic_magic_square`, `historical_ac_range`, `custom_locked_numbers`.

The full reference is in [`docs/filters/LOTTERY_FILTERS_REFERENCE.md`](../../../filters/LOTTERY_FILTERS_REFERENCE.md). The discovery guide is [`FILTER_DISCOVERY_GUIDE.md`](../../../filters/FILTER_DISCOVERY_GUIDE.md).

## How to read a filter

A filter removes tickets that were all equally likely. It can cut the cost of a set of tickets. It does not change the chance of a ticket that stays. A filter whose range comes from past draws describes the past. Test it on draws that you did not use to set the range.

See also [using filters](how-to-use-lottery-software-filters-to-filtered-out-bad-combinations.md) and [filters in practice](../../guides/filters-in-practice.md).

## Code

`engine/modules/filters/` (tiers 1 to 5) and `engine/modules/harmony.py` (the harmony filters).
