# Building Sets of Tickets

This guide shows the commands that produce tickets and how to choose between them.

## One strategy

`./p4lottery suggest <lottery> --strategy <name> --count N`. Strategy families: statistical (`markov`, `bayesian`, `weighted`, `monte_carlo`, `pattern`, `momentum`, `spectral`, `streak`), machine learning (`logistic`, `random_forest`, `gradient_boost`, `knn`), ensembles (`voting:s1,s2`), deep learning, and the "fun" tier. Run `./p4lottery strategies` for the full list.

Options that shape the result:

| Option | Meaning |
|---|---|
| `--pool` | Use only these numbers. |
| `--key` | Put these numbers in every ticket. |
| `--filters`, `--k-of-n` | Apply filters, with a tolerance. |
| `--temp` | The temperature of the random choice. |

The "fun" strategies are opt-in and are kept apart from the production presets. The studies in `reports/br/studies/` found no strategy with a reliable lift.

## Several tickets

- `./p4lottery multi-ticket <lottery> --count N` builds tickets that overlap little.
- `./p4lottery portfolio <lottery>` builds a diversified portfolio.
- `./p4lottery hedge` builds a hedging portfolio.
- `./p4lottery omni <lottery> --budget <amount>` fits a wheel to a budget.

## Why diversity matters

The expected number of winning tickets is the number of tickets times the chance of one ticket. It does not depend on how much the tickets overlap. Overlap changes how the wins cluster. Tickets that overlap a lot tend to win together or not at all. A diverse set spreads the chance of at least one prize over more outcomes. It does not raise the expected number of prizes.

## Games with a bonus ball

In a game with a bonus ball, the engine keeps two pools. `DrawRules` holds `number_range` and `pick_count` for the main numbers, and `bonus_range` and `bonus_count` for the bonus. A ticket for such a game has main numbers and bonus numbers. See [game rules and odds](game-rules-and-odds.md).

## From tickets to a cart

`./p4lottery dispatch --game br --file bets.json --budget <total> --dry-run` checks a bet file. You log in and pay in the browser. See the README and `docs/agents/browser-dispatch.md`.
