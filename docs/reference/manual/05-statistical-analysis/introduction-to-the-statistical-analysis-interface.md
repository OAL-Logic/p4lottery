# Statistical Analysis: Overview

The Analysis tab of the desktop studio shows 15 views of the draw history of one lottery. Each view draws a chart and fills a table. The tables list the newest draw first.

## Where to find it

- **Desktop**: Analysis tab. Pick a view in the list at the top.
- **Command line**: `./p4lottery analyze <lottery> --module frequency|deviation|correlation|dashboard`. Use `--limit N` to read only the last N draws. Not every view has a command.

## The views

| View | What it counts | Page |
|---|---|---|
| Frequency Distribution | How often each number came out | [hot-cold](hot-cold.md) |
| Actual Skips Statistics | Draws between two appearances of a number | [actual-skip](actual-skip.md) |
| Sum Range Bell Curve | The sum of each draw | [sum](sum.md) |
| Positional Matrix Heatmap | Which number lands in which sorted position | below |
| Odd/Even & High/Low Balance | Odd count and high count per draw | [odd-even](odd-even.md) |
| Arithmetic Complexity (AC) Distribution | The AC value of each draw | [AC value guide](../../guides/ac-value.md) |
| Root Sum Distribution | The digital root of each sum | [sum](sum.md) |
| Decade Distribution | Numbers per block of ten | [range](range.md) |
| Consecutive Groups Analysis | Runs of consecutive numbers | [successive](successive.md) |
| Prime & Composite Balance | Prime numbers per draw | below |
| Unit Digit Analysis | The last digits of the numbers | [units-number](units-number.md) |
| Distance Analysis | Spread and gaps between sorted numbers | [distance](distance.md) |
| Divisibility Analysis | Multiples of 3 to 10 | [divided](divided.md) |
| Prior Drawing Repeat Analysis | Numbers that repeat from the previous draw | [prior-drawing](prior-drawing.md) |
| Pair Co-occurrence Matrix | How often two numbers came out together | below |

## Three views without their own page

- **Positional Matrix Heatmap.** Each draw is sorted. The view counts how often each number appears in position 1, position 2, and so on. The table gives, for each number, the position where it peaks and the share of that peak.
- **Prime & Composite Balance.** A draw has a prime count and a composite count. The chart shows how many draws had 0, 1, 2, and more primes. The view also reports how many primes the pool holds.
- **Pair Co-occurrence Matrix.** The matrix has one row and one column per number. A cell counts the draws that held both numbers. The table gives, for each number, its most frequent partner. The command `./p4lottery pair-analysis` reports the same idea on the command line.

## How to read the results

These views describe the past. Every combination has the same chance in the next draw. A pattern in a chart does not show that a number is more likely. If you test a pattern, test it on draws that you did not use to find it, and count how many patterns you tried. See the evidence summary in the [README](../../../../README.md).

## Code

`desktop/src/tabs/analysis.py` and `engine/modules/filters/__init__.py` (the counting helpers).
