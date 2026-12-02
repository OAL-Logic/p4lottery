# Frequency Distribution (Hot and Cold Numbers)

This view counts how many times each number came out in the loaded draws.

## Where to find it

- **Desktop**: Analysis tab, view "Frequency Distribution".
- **Command line**: `./p4lottery analyze <lottery> --module frequency`. Also `./p4lottery number-heat`.

## What it computes

- The count of each number over all loaded draws.
- **Hot** numbers: the three most frequent numbers. **Cold** numbers: the three least frequent. The chart colors them differently.
- The command-line module adds an expected count and a Chi-squared test of uniformity.

## The expected values

For a pool of $N$ numbers and $k$ numbers per draw, each number is expected in $D \cdot k / N$ of $D$ draws. The command-line module compares each count with this value:

$$z = \frac{\text{count} - E}{\sqrt{E \, (1 - 1/N)}}$$

where $E$ is the expected count per number. The Chi-squared test gives one $p$-value for the whole table. A $p$-value of 0.05 or more shows no sign that the numbers differ from uniform.

## How to read it

- With many numbers, a few of them will always look hot or cold by chance. The extremes of a table are not evidence of bias.
- A hot number has no higher chance in the next draw. Draws are independent.
- A count over a short window is noisy. Use the sample size $D$ when you compare numbers.

## Code

`desktop/src/tabs/analysis.py` and `engine/modules/frequency.py`.
