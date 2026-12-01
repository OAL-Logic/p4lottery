# Analyzing the Draw History

This guide shows a short workflow to study the past draws of one lottery. It describes the history. It does not predict a draw.

## Workflow

1. **Load the draws.** `./p4lottery fetch <lottery>`.
2. **Run the scan.** `./p4lottery scan <lottery>`. The scan has six layers. The fairness layer tests the numbers for uniformity with a Chi-squared test. A $p$-value of 0.05 or more shows no sign of bias.
3. **Read the tables.** `./p4lottery analyze <lottery> --module frequency` (also `deviation`, `correlation`, and `dashboard`). Use `--limit N` for the last N draws and `--top N` to size the tables.
4. **Look at more views.**
   - `./p4lottery number-heat` shows a grid of numbers by recent draws.
   - `./p4lottery number-timeline <lottery> <number>` shows the history of one number.
   - `./p4lottery gap-forecast` and `./p4lottery draw-clock` show skips.
   - `./p4lottery pair-analysis` shows pairs that came out together.
5. **Use the desktop views.** The Analysis tab has 15 views. See the [overview](../manual/05-statistical-analysis/introduction-to-the-statistical-analysis-interface.md).

## How to read the results

- **Sample size.** Say how many draws you used. A table over 30 draws is noisy.
- **Chance patterns.** With 15 views and dozens of numbers, some pattern always appears. If you look at 50 patterns, about 2 or 3 will pass a test at $p < 0.05$ by chance alone.
- **Out of sample.** To test a pattern, find it in the first part of the history and score it on the rest.
- **No effect on the next draw.** Every combination has the same chance. A hot number, a long skip, or a typical sum does not change it.

Our own studies found no strategy with a reliable lift. See the Evidence status box in the [README](../../../README.md) and `reports/br/studies/`.

## Related pages

[Hot and cold numbers](../manual/05-statistical-analysis/hot-cold.md), [skips](skips-and-overdue-numbers.md), [sums](../manual/05-statistical-analysis/sum.md), [odd and even](../manual/05-statistical-analysis/odd-even.md).
