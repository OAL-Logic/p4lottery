# Using Filters Step by Step

## 1. Choose the filters

List the catalog and read the filters that you want. See [the filter system](base-filters.md).

## 2. Test one ticket

```bash
./p4lottery docs --filter structural_ac_value --ticket 4,11,23,35,48,59
```

The command shows the formula, a diagram, and the result for your ticket.

## 3. Watch a funnel

```bash
./p4lottery filter-funnel br/mega-sena --pool 1,2,3,4,5,6,7,8,9,10,11,12 \
  --filters parity,spread,historical_ac_range
```

The funnel starts with all combinations of the pool and shows how many each filter removes. For this pool of 12 numbers, 924 combinations start. The odd-count filter leaves 886. The spread filter then removes all 886, because 12 low numbers cannot span the range that the filter asks for. Zero combinations survive. This is a useful warning: a strict chain of filters can remove everything.

## 4. Generate with filters

```bash
./p4lottery suggest br/lotofacil --filters sum_range,parity,breadth --count 3
./p4lottery suggest br/lotofacil --filters sum_range,parity,breadth --k-of-n 2 --count 3
```

`--filters` takes filter names separated by commas. `--k-of-n 2` accepts a ticket when 2 of the 3 filters pass. `--strict-filters` demands that every filter passes and turns off this relaxation.

## 5. Check the cost

Count how many tickets stay and what they cost. The point of a filter is to cut cost, not to raise the chance of a ticket.

## Code

`engine/cli/commands/` (the `docs`, `filter-funnel`, and `suggest` commands) and `engine/modules/harmony.py`.
