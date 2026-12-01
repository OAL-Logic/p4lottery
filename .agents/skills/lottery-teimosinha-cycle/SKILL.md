---
name: lottery-teimosinha-cycle
description: Builds one Teimosinha ticket per game that follows the current number cycle and passes the structural filters. Use when the user asks for a Teimosinha (repeated ticket) with cycle numbers, missing numbers, or "dezenas faltantes do ciclo" for Mega-Sena, Lotofácil, or any other game.
---
# Lottery Teimosinha Cycle (`p4lottery` Workflow Skill)

Use this skill to build one ticket per game for a Teimosinha window. The ticket follows the current number cycle. This skill only orchestrates `./p4lottery`. Never create a separate CLI.

## Definitions

- A cycle closes when every number of the pool has appeared at least once.
- A missing number has not appeared since the cycle started.
- A Teimosinha repeats the same ticket for W consecutive draws.

## Mathematical properties (exact)

- Draws are independent. Each number keeps the chance $k/P$ per draw, whatever its cycle state.
- All tickets of the same size have the same win probability.
- The cycle does not predict. It only gives a rule to pick among equal tickets.

## Valid Teimosinha windows

| Game | Windows (draws) |
|---|---|
| Mega-Sena, Dupla Sena | 2, 3, 4, 6, 8, 9, 12 |
| Lotofácil, Quina | 3, 6, 12, 18, 24 |
| Lotomania | 2, 4, 8 |
| Dia de Sorte | 3, 6, 9, 12 |

Check `./p4lottery teimosinha --help` if Caixa changes the options.

## Steps

1. **Collect inputs.** Ask for the game and the window W only if the user did not give them. Never ask for a birth date or a name. This workflow needs no personal data.
2. **Refresh data.** Run `./p4lottery fetch <game>`. Read the last draw number and date it prints.
3. **Scan.** Run `./p4lottery scan <game>`. Report the fairness layer and the verdict.
4. **Read the cycle and the evidence.**
   `./p4lottery cycle <game> --draws <W> --evidence`
   Report these values:
   - Current cycle length, progress, and the missing numbers.
   - Exact chance that the cycle closes inside W draws.
   - Expected cycle closures inside W (window divided by mean cycle length).
   - Walk-forward $z$ and sample size $N$.
5. **Build the ticket.**
   `./p4lottery cycle <game> --draws <W> --ticket --top 3`
   Take ticket 1 unless the user prefers another. The default filters are `balanced`, `birthday_bias`, and `quadrant_balance`. Pass `--filters` to change them.
6. **Cost check.** Multiply the ticket price by W. Prices are in `docs/reference/pricing-and-multiple-bets.md`.
7. **Optional bet file.** Write `.scratch/<slug>/apostas.json` as a list of `{"modalidade", "descricao", "jogos", "teimosinha"}` items. Validate it:
   `./p4lottery dispatch --game br --file <file> --budget <total BRL> --dry-run`
   Set `--budget` to at least the total cost. The default is BRL 80 and silently drops tickets above it.
8. **Report.** Give the commands, the tickets, the cost, and the honesty block below.

## How to read the cycle for the window

- Few draws left to close (Lotofácil, 1 missing number): the cycle closes in the first draws. A ticket held for 24 draws outlives about five cycles. The cycle rule matters for the first draws only.
- Many numbers missing (Mega-Sena, 20 missing): the cycle stays open for the whole window. The ticket stays consistent with the cycle for all W draws.

## Honesty block (always include)

- State $N$, the observed share, the expected share $k/P$, and $z$ from step 4.
- If $|z| < 1.96$, write "no edge detected". Never write "high chance" or "likely to be drawn".
- Say that the filters and the cycle change the ticket pattern. They do not change the win probability.
- The only real lever is crowd avoidance. Fewer players share a prize on numbers above 31. This changes the payout if you win. It does not change the chance to win.
- Expected return per ticket is fixed by the game rules and stays below the price.

## Rules

- Keep every number game-agnostic. Read the pool and pick count from `DrawRules`. Test any change on Mega-Sena 6/60, Lotofácil 15/25, and Powerball 5/69+1/26.
- Never run `dispatch` without `--dry-run` unless the user asks. The user logs in and pays in the browser.
