# 04. Filters and History Analysis in a Vendor Product

Source pages: 12 pages (16 clipped files) from `samlotto.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

The pages document the filtering and analysis features of one commercial lottery program.

- **A large filter catalog.** The vendor lists 18 advanced filters and about 50 base filters. One page title says 52 base filters. Another page says 50. The base filters start with simple counts: odd numbers, even numbers, high numbers, and low numbers. The advanced filters work on counts and sums of number subsets, for example the sum of the high numbers, the sum of the low numbers, the sum of the odd numbers, and the sum of the even numbers.
- **Setting the parameters.** The program can fill the filter ranges from the history of past draws. The user can also set the ranges by hand. Several filters can run together.
- **Fault tolerance.** When many filters run at once, one wrong range can remove the winning ticket. The page proposes a logical condition: a ticket passes if it satisfies enough of the filters, not all of them.
- **Number groups.** A user defines a group of numbers, for example 20 numbers, and asks that each ticket hold 3 or 4 of them.
- **Arithmetic Complexity (AC) value.** The AC value measures how much the differences between the numbers of a ticket vary. The program charts the AC values of past draws and filters tickets by a range of AC values.
- **Actual skips.** The page defines a skip as the number of draws since a number last appeared. The program shows skip patterns to help the user set filter ranges.
- **Odd-even and low-high patterns.** A ticket is written as a string such as EOE or HLH. The program counts how often each pattern came out and proposes to keep the common ones.
- **Positions.** The user can limit filters and counts to some positions of the sorted ticket. The bonus number is outside the default positions.
- **Hit counts.** A diagnostic counts how often each number appears across a set of tickets. After full generation, every number appears the same number of times. Filters and wheels change those counts.
- **History analysis.** The product offers more than 15 methods to analyze past results. The vendor presents them as a way to choose filter ranges.
- **Choosing numbers.** A page lists manual ideas: hot and cold numbers, numbers from the last draw, numbers next to them, and a trend chart.

## Our view

- **A filter is a restriction.** It removes tickets that were equally likely. It can reduce the cost of a wheel or a set of tickets. It does not raise the chance of one remaining ticket.
- **Setting ranges from history is a form of fitting.** A range chosen from past draws describes the past. It needs an out-of-sample test before anyone calls it useful.
- **The fault-tolerance idea is sound.** An all-or-nothing rule is fragile, because the rules are fitted. An N-of-M rule limits the damage of one bad range.
- **Odds are not changed by "patterns".** The count of odd and even numbers has a known distribution. Common patterns are common because more combinations have them.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Base and advanced filters | The filter catalog (`./p4lottery docs filters`) and the harmony filters in `engine/modules/harmony.py` |
| AC value | The `structural_ac_value` and `historical_ac_range` filters |
| Fault tolerance | The N-of-M relaxer (`k_of_n` in `engine/modules/harmony.py`) |
| Number groups | The tier-5 `custom_*` filters, for example `custom_include_at_least_one` and `custom_exclude_set` |
| Skips and overdue numbers | `./p4lottery gap-forecast`, `./p4lottery draw-clock`, and `./p4lottery cycle` |
| History analysis | `./p4lottery analyze` and `./p4lottery number-heat` |
| Filter inspection | `./p4lottery docs --filter <id> --ticket <numbers>` |

Do not read this table as proof that p4lottery reimplements the vendor product. These ideas are common in lottery analysis. Compare the code before you make such a claim.
