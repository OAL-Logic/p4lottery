# 03. Wheels and Ticket Reduction

Source pages: 8 pages (9 clipped files) from `saliu.com`, `lottoexpert.net`, and `samlotto.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

- **What a wheel is.** A wheel (a reduced system) picks a pool of numbers and plays only some of the combinations of that pool. Each wheel states a guarantee in advance. For example, it promises a minimum match if enough winning numbers fall inside the pool.
- **Full and abbreviated wheels.** A full wheel plays every combination of the pool. An abbreviated wheel plays fewer tickets and gives a weaker guarantee.
- **Free wheels and large pools.** Some `saliu.com` pages offer ready-made wheels and discuss balanced designs. One page refers to wheels for pools of 9, 12, 18, and 21 numbers.
- **Wheels plus a bias.** One page combines an 18-number wheel with a low or high bias on triples of numbers.
- **Big pools from real data.** Two pages describe programs that build combinations from a pool of 10 numbers for 5-number games, or 12 numbers for 6-number games, using real drawings as input.
- **Wheel size limits.** One vendor page says that its wheels cover most pick sizes, from pick 2 to pick 7 and from pools of up to 90 numbers.
- **Number order in a wheel.** A vendor page notes that, in a standard wheel, numbers placed in the first positions appear in more tickets. It proposes to rearrange the positions or to use a custom wheel.
- **A "guarantee" after filtering.** A vendor page describes a feature that removes combinations after a wheel. It says that this keeps the spread of numbers across the tickets, so the player can use more numbers for the same number of tickets.

## Our restatement

A wheel is a covering design $C(v, k, t, m)$:

- $v$ is the size of the pool.
- $k$ is the size of a ticket.
- $t$ is the match that the design guarantees.
- $m$ is the number of winning numbers that must fall inside the pool.

The guarantee holds only when at least $m$ winning numbers are inside the pool. A wheel does not raise the chance of that event. It changes how the matches are spread over your tickets.

If you remove tickets from a wheel with a filter, the guarantee can break. Check the result before you claim a guarantee.

## Claims to treat with care

- "Better" or "best" wheel claims. The size of a design is a number that anyone can verify. The best size is unknown for most $(v, k, t)$.
- A guarantee that does not name its condition. Ask for $m$.
- Reduction that keeps "the same distribution". Spread is not coverage. Test coverage directly.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Wheel generation | `./p4lottery wheel` and `engine/wheels/` (the catalog of 2,360 covering designs) |
| Evolved wheels | `./p4lottery genetic-wheel` |
| Wheels that fit a budget | `./p4lottery omni` and `engine/wheels/budget_wheel.py` |
| Diverse ticket sets | `./p4lottery multi-ticket` |
| Checking a guarantee | The `lottery-combinatorics` skill and its `verify_cover.py` checker |
