# Sum Range Bell Curve and Root Sum

Two views study the sum of the numbers of a draw.

## Where to find it

- **Desktop**: Analysis tab, views "Sum Range Bell Curve" and "Root Sum Distribution".
- **Filters**: `sum_range` (harmony filter) and the sum filters of the catalog (`./p4lottery docs filters`).

## Sum Range Bell Curve

- The view computes the sum of every draw and fits a normal distribution. It draws the histogram, the fitted curve, and a table with the ticket sum and the deviation $z = (s - \mu) / \sigma$ of each draw.

For a pool $1, \dots, N$ and $k$ numbers per draw, the exact mean and variance of the sum are:

$$\mu = \frac{k(N+1)}{2}, \qquad \sigma^2 = \frac{k(N-k)(N+1)}{12}$$

| Game | $\mu$ | $\sigma$ |
|---|---|---|
| Mega-Sena (6 of 60) | 183.0 | 40.58 |
| Lotofácil (15 of 25) | 195.0 | 18.03 |
| Quina (5 of 80) | 202.5 | 50.31 |

The distribution of sums is close to a bell curve. A band of $\pm 1.04\,\sigma$ around the mean holds about 70% of all combinations. This is a property of all combinations, not only of past draws. A ticket inside the band is a typical ticket. It does not have a higher chance than a ticket outside the band.

## Root Sum Distribution

The root sum is the digital root of the sum: $1 + (s - 1) \bmod 9$, or 0 when $s = 0$. It is a digit from 1 to 9. The view counts the draws for each digit and compares each count with $D / 9$.

**Example.** The ticket 04 11 23 35 48 59 has a sum of 180. Its root sum is 9.

The digit sum is a weak summary of a draw. Its distribution is not exactly uniform for every game, so $D / 9$ is only a reference line.

## Code

`desktop/src/tabs/analysis.py` and `get_root_sum` in `engine/modules/filters/__init__.py`.
