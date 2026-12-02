# Actual Skips Statistics

A skip is the number of draws between two appearances of the same number. This view shows the current, the average, and the maximum skip of every number.

## Where to find it

- **Desktop**: Analysis tab, view "Actual Skips Statistics".
- **Command line**: `./p4lottery gap-forecast`, `./p4lottery draw-clock`, and `./p4lottery cycle`.

## Definitions

Number the loaded draws $0, 1, \dots, D-1$, oldest first. For one number, let $i_1 < i_2 < \dots < i_m$ be the draws where it appeared.

- **Gaps**: $g_j = i_{j+1} - i_j - 1$. A number that appears in two consecutive draws has a gap of 0.
- **Average skip**: the mean of the gaps. It is 0 when the number appeared once or never.
- **Maximum skip**: the largest gap.
- **Current skip**: $D - 1 - i_m$, the draws since the last appearance.

**Example.** A number appeared in draws 2, 5, 6, and 12 of 15 draws. The gaps are 2, 0, and 5. The average skip is 2.33, the maximum is 5, and the current skip is 2.

## How to read it

- A current skip far above the average only says that the number has been absent for a long time.
- If draws are independent, the chance of a number does not depend on its skip. A number is not "due".
- The cycle view groups the same idea: a cycle closes when every number has appeared at least once. `./p4lottery cycle <lottery> --draws W --evidence` runs a walk-forward test on the numbers that are still missing. On the data that we tested, it found no edge: Mega-Sena $N$ = 2892, $z$ = -1.71, and Lotofácil $N$ = 3642, $z$ = +0.80.

## Code

`desktop/src/tabs/analysis.py` and `engine/modules/cycle.py`.
