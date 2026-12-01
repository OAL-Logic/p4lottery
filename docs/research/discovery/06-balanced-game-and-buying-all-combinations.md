# 06. The Sum-Range Idea and Buying Every Combination

Source pages: 2 pages, one from `smartluck.com` and one from `VnExpress International`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

- **The balanced game (smartluck.com).** The page says that you are more likely to win if the sum of your numbers falls inside the range that holds the most probable 70% of sums. It credits an author who found that more than 70% of draws have a sum in a middle band. It also gives a short history of the idea.
- **A man who bought every combination (VnExpress International).** The article tells the story of a mathematician who won lottery jackpots 14 times. He used a large operation that bought a very large number of combinations, so the jackpot ticket was among them. Lottery operators later changed their rules.

## Our restatement

**The sum range.** The sum of the numbers of a draw follows a bell-shaped distribution. A band of about $\pm 1.04$ standard deviations around the mean holds about 70% of the combinations. The band is a property of all combinations, not only of past draws.

- Playing a ticket inside the band keeps about 70% of all tickets as candidates.
- It does not change the chance of the ticket. Every combination has the same chance.
- In our blind baseline study, the Lotofácil band is $[176, 214]$ with midpoint $195$ and $\sigma = 18.3$.

The wording "you are more likely to win" is the weak point of the page. The exact statement is: most draws have a typical sum, and most tickets do too.

**Buying every combination.** Buying all combinations guarantees the jackpot, if the draw is fair. The cost is the number of combinations times the price of a ticket:

| Game | Combinations | Ticket price | Cost to buy all |
|---|---|---|---|
| Mega-Sena (6 of 60) | 50,063,860 | R$ 6.00 | R$ 300,383,160.00 |
| Lotofácil (15 of 25) | 3,268,760 | R$ 3.50 | R$ 11,440,660.00 |

The prices come from `docs/reference/pricing-and-multiple-bets.md` and may change. The method pays only if the jackpot is larger than the cost, and only if few other players share the prize. The cost is large, and a shared jackpot lowers the gain. The article also shows that organizers can change the rules when the method succeeds.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Sum range | The `sum_range` filter and the sum ranges in the filter catalog |
| Expected value of a jackpot | `./p4lottery prize-ev` |
| Staking | `./p4lottery kelly` |
| Covering many combinations | `./p4lottery wheel`, `./p4lottery multi-ticket`, and `./p4lottery hedge` |
