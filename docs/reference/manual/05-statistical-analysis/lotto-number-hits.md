# Number Hits and Skips

Two views describe each number of the pool: how often it came out, and how long it stayed away.

## Where to find it

- **Desktop**: Analysis tab, views "Frequency Distribution" (hits) and "Actual Skips Statistics" (skips).
- **Command line**: `./p4lottery analyze <lottery> --module frequency`, `./p4lottery number-heat`, and `./p4lottery number-timeline <lottery> <number>`.

## What is counted

- **Hits**: the number of loaded draws that contain the number.
- **Skips**: the draws between two appearances of the number, the average and maximum skip, and the draws since the last appearance.

Read the exact rules on the pages [hot and cold numbers](hot-cold.md) and [skip statistics](actual-skip.md).

## What to expect

In $D$ draws of $k$ numbers from a pool of $N$, each number is expected in $D \cdot k / N$ draws. This is a share of $k / N$ of the draws.

| Game | Share of draws that hold a given number |
|---|---|
| Mega-Sena (6 of 60) | 10% |
| Lotofácil (15 of 25) | 60% |
| Quina (5 of 80) | 6.25% |

## How to read it

A table of hits always has a most frequent and a least frequent number. With a few hundred draws, the gap between them is mostly chance. Use the Chi-squared test of the command-line module before you call a number "hot". Even then, a count of the past does not change the chance of the next draw.
