# Wheeling Systems

A wheel turns a pool of numbers into a smaller set of tickets. The wheel states in advance what it guarantees.

## Where to find it

- **Command line**: `./p4lottery wheel <lottery> --pool <numbers> --mode full|key|abbreviated|budget`.
- **Desktop**: Wheeling tab. It offers Full Wheel, Abbreviated Wheel, and Key Number Wheel, and the buttons "Generate Golden Wheel", "Position Number Tickets...", and "Send to Verification Desk".

## Wheel types

| Mode | What it does |
|---|---|
| `full` | Plays every combination of the pool. A pool of $v$ numbers for tickets of $k$ numbers gives $\binom{v}{k}$ tickets. |
| `key` | Plays every combination that contains the key numbers (`--keys`). |
| `abbreviated` | Plays fewer tickets and gives a weaker guarantee (`--guarantee`). |
| `budget` | Fits the wheel to a money limit (`--budget`). |

Other options: `--test <numbers>` evaluates the wheel against winning numbers, and `--preset` uses a predefined pool.

**Example.** `./p4lottery wheel br/mega-sena --pool 1,2,3,4,5,6,7,8 --mode full` prints the 28 tickets of $\binom{8}{6}$.

| Pool size $v$ | Full wheel for 6 numbers |
|---|---|
| 8 | 28 tickets |
| 10 | 210 tickets |
| 12 | 924 tickets |

## What a guarantee means

A guarantee has a condition. It holds only when enough winning numbers fall inside your pool. A wheel does not raise the chance of that event. If you remove tickets from a wheel with a filter, the guarantee can break. Check a claim with the covering-design checker of the `lottery-combinatorics` skill.

See also the [wheeling guide](../../guides/wheeling-in-practice.md).

## Code

`engine/wheels/` and `engine/cli/commands/` (the `wheel` command).
