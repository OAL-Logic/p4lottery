# 05. Ticket Generation, Prediction Claims, and Game Guides

Source pages: 13 pages (15 clipped files) from `samlotto.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

- **Generation modes.** The program builds tickets in three ways. The standard mode takes a chosen set of numbers and either lists every combination or applies a wheel. The position mode builds tickets position by position. The smart mode uses past draws.
- **Smart generation.** The user sets an analysis depth, which is the number of past draws to consider. The vendor says its own algorithms produce the tickets. The pages do not give the formulas.
- **Full combinations of a chosen set.** A page explains that a set of chosen numbers can only be certain to contain the jackpot ticket if the program lists every combination of that set.
- **Bonus numbers.** For games with a bonus ball, such as Powerball and Mega Millions, a page shows two ways to add the bonus to tickets: all of them, or in turn.
- **Pick 3 and Pick 4.** A companion program builds digit tickets by position, by one line (a wheel), or by sum value. A free "tic-tac-toe" tool builds Pick 3 tickets with mirror numbers.
- **A prediction algorithm.** One page offers manual prediction tools and an algorithm. It also shows how to check the "success rate" of a prediction on past draws.
- **Step-by-step workflows.** Two pages walk through Powerball and Mega Millions: update the results, pick numbers, generate full combinations, and filter them.
- **Game guides.** The pages for Brazil's Quina and Mega-Sena and for US Powerball give the odds and a list of tips. The tips tell the player to choose numbers from different groups and to use a given pattern. The Mega-Sena guide says that a player can bet on 6 to 15 numbers.

## Facts that we can check

| Game | Odds of the jackpot | Check |
|---|---|---|
| Quina (5 of 80) | 1 in 24,040,016 | $\binom{80}{5}$ = 24,040,016 |
| Powerball (5 of 69, plus 1 of 26) | 1 in 292,201,338 | $\binom{69}{5} \times 26$ = 292,201,338 |

Both figures match the exact combinatorial counts.

## Claims to treat with care

- **Prediction.** A page offers algorithms that "predict" the next draw. If draws are independent, no algorithm can do better than chance. Our studies found no strategy with a reliable lift. See the [README](../../../README.md).
- **Success rate on history.** A rate measured on past draws is in-sample when the algorithm used those draws. Use a walk-forward test: train on earlier draws and score only the next draw.
- **Pattern tips.** Advice to pick from different groups or to follow a pattern does not change the chance of a ticket. It can change how many players share a prize if you win.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Ticket generation | `./p4lottery suggest`, `./p4lottery multi-ticket`, and `./p4lottery portfolio` |
| Wheel-based sets | `./p4lottery wheel` and `./p4lottery omni` |
| Bonus-ball games | The Powerball and Mega Millions adapters in `engine/adapters/us/` |
| Brazil games | The adapters in `engine/adapters/br/` for Mega-Sena and Quina |
| Honest scoring on history | `./p4lottery backtest --prev` (blind, out-of-sample) |
| Filling a cart | `./p4lottery dispatch` (you log in and pay in the browser) |
