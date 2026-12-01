# Game Rules and Odds

These values come from the adapters in `engine/adapters/`. The jackpot chance is exact: $\binom{N}{k}$ for the main numbers, times the combinations of the bonus numbers.

| Game | Id | Main pool | Main picks | Bonus pool and picks | Jackpot chance |
|---|---|---|---|---|---|
| Mega-Sena | `br/mega-sena` | 1 to 60 | 6 | none | 1 in 50,063,860 |
| Lotofácil | `br/lotofacil` | 1 to 25 | 15 | none | 1 in 3,268,760 |
| Quina | `br/quina` | 1 to 80 | 5 | none | 1 in 24,040,016 |
| Dupla Sena | `br/dupla-sena` | 1 to 50 | 6 | none | 1 in 15,890,700 |
| Dia de Sorte | `br/dia-de-sorte` | 1 to 31 | 7 | 1 of 12 | 1 in 31,554,900 |
| +Milionária | `br/mais-milionaria` | 1 to 50 | 6 | 2 of 6 | 1 in 238,360,500 |
| Powerball | `us/powerball` | 1 to 69 | 5 | 1 of 26 | 1 in 292,201,338 |
| Mega Millions | `us/mega-millions` | 1 to 70 | 5 | 1 of 25 | 1 in 302,575,350 |
| EuroMillions | `eu/euro-millions` | 1 to 50 | 5 | 2 of 12 | 1 in 139,838,160 |
| Lotomania | `br/lotomania` | 0 to 99 | 50 | none | Not listed here |

## Notes

- **Dia de Sorte**: the bonus is the "month of luck", a number from 1 to 12.
- **+Milionária**: the bonus is two "trevos" out of 6.
- **Lotomania**: the pool starts at 00. A ticket has 50 numbers. The prize tiers differ from the other games, so this guide does not list a jackpot chance.
- **Dupla Sena**: each ticket plays two draws. The chance above is for one draw.
- **Prices**: ticket prices change. Read them in [`pricing-and-multiple-bets.md`](../pricing-and-multiple-bets.md).
- **Budget**: see [`responsible-gaming-and-budgeting.md`](../responsible-gaming-and-budgeting.md).

## What the odds tell you

The expected return of a ticket is below its price in a fair lottery. No choice of numbers changes the chance of a ticket. The odds are the same for every combination of a game.
