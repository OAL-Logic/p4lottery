# The Arithmetic Complexity (AC) Value

The AC value measures how varied the differences between the numbers of a ticket are.

## Definition

For a ticket of $k$ numbers, take all differences $x_j - x_i$ with $i < j$ of the sorted numbers. Let $d$ be the number of distinct differences. The AC value is:

$$AC = d - (k - 1)$$

The smallest value is 0. Two limits bound the largest value:

- A ticket of $k$ numbers has at most $\binom{k}{2}$ differences, so $AC \le \binom{k}{2} - (k - 1)$.
- A pool $1, \dots, N$ has only $N - 1$ possible differences, so $AC \le N - k$.

The largest value is the smaller of the two. For Mega-Sena (6 of 60) it is $\min(10, 54) = 10$. For Lotofácil (15 of 25) it is $\min(91, 10) = 10$.

## Examples

| Ticket | Distinct differences | AC |
|---|---|---|
| 04 11 23 35 48 59 | 13 | 8 |
| 01 02 03 04 05 06 | 5 | 0 |

A ticket of six consecutive numbers has only the differences 1 to 5, so its AC is 0. A ticket with spread-out numbers has many different differences, so its AC is high.

## In p4lottery

- **Desktop**: Analysis tab, view "Arithmetic Complexity (AC) Distribution". It marks a draw as low when its AC is below half of $\binom{k}{2} - (k - 1)$.
- **Known limit of the view**: In a dense game such as Lotofácil, this threshold is 45.5, and no ticket can reach it. The view then marks almost every draw as low. Read the histogram, not the flag, for dense games.
- **Filters**: `structural_ac_value` and `historical_ac_range`. Inspect them with `./p4lottery docs --filter structural_ac_value --ticket 4,11,23,35,48,59`.

## How to read it

In a simulation of 40,000 random Mega-Sena tickets, 31% reached the maximum of 10, and 99% reached 5 or more. In 40,000 random Lotofácil tickets the median was 9 and the maximum is 10. A filter on the AC value removes the rare, regular tickets. It does not make the remaining tickets more likely. See [filters in practice](filters-in-practice.md).

## Code

`get_ac_value` in `engine/modules/filters/__init__.py`.
