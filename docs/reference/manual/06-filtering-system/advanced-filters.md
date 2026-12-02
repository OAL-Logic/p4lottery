# Historical and Custom Filters

Two tiers need more input than a plain ticket.

## Tier 4: historical filters

These filters compare a ticket with the draw history. Examples: `historical_ac_range`, `historical_cold_numbers`, `historical_common_pair`, `historical_common_triplet`, `historical_consecutive_pattern`, `historical_decade_pattern`, and `historical_median_range`. They need the draws of the lottery. Run `./p4lottery fetch <lottery>` first.

A range that comes from history is a fitted value. Check it out of sample before you trust it.

## Tier 5: custom filters

These filters use sets that you choose. Examples: `custom_exclude_set` (no number of the set may appear), `custom_include_at_least_one`, `custom_locked_numbers` (every number of the set must appear), `custom_forbidden_pairs`, `custom_extreme_value`, `custom_golden_ratio`, and `custom_inner_core`.

## Combining filters with a tolerance

Several filters at once are strict. One wrong range can remove every ticket. The option `--k-of-n` of `./p4lottery suggest` accepts a ticket if at least K of N filters pass. The engine implements this as `k_of_n` in `engine/modules/harmony.py`.

## Code

`engine/modules/filters/tier4_historical.py`, `engine/modules/filters/tier5_custom.py`, and `engine/modules/harmony.py`.
