# 01. Probability, Randomness, and Markov Ideas

Source pages: 8 pages (10 clipped files) from `saliu.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages discuss

- **A formula that links probability, trials, and certainty.** The author calls it the Fundamental Formula of Gambling (FFG). It relates the chance $p$ of one event, the number of trials $N$, and a degree of certainty $DC$ that the event happens at least once. A second page derives it step by step with logarithms.
- **Randomness as repetition plus absence.** The author describes a random sequence as a mix of repeats and gaps. He ranks events by "degree of randomness". The opposite pole is certainty, which he says no real event reaches.
- **A claim about strategies.** One page argues that no event escapes randomness. Events differ in probability, so they differ in the degree of certainty that a long run gives. It says the certainty grows quickly as the number of trials grows.
- **The combination 1-2-3-4-5-6.** The page sets two opinions side by side. One says that the combination is as likely as any other. The other says that it should almost never come out. The author appeals to the standard deviation of the draw.
- **Markov chains, followers, and pairs.** The page explains first-order Markov ideas for draws. A "follower" is a number that tends to appear after another number in the next draw.
- **Random numbers.** One page covers how to generate random sets: exponents, permutations, arrangements, and combinations.
- **Lexicographic order.** One page gives algorithms that map a combination to its sequence number, and back. It treats the bonus ball of Powerball, Mega Millions, and EuroMillions.

## Our restatement of the formula

For independent trials with a fixed chance $p$, the chance of at least one hit in $N$ trials is $1 - (1 - p)^N$. Set this equal to $DC$ and solve for $N$:

$$N = \frac{\ln(1 - DC)}{\ln(1 - p)}$$

This is exact arithmetic. It is not a new law. It tells you how many draws you need for a chance $DC$ of seeing at least one hit. It does not tell you which draw hits.

| Event | $p$ | Draws for $DC = 0.5$ | Draws for $DC = 0.9$ |
|---|---|---|---|
| Mega-Sena jackpot (6 of 60) | $1 / 50{,}063{,}860$ | about 34.7 million | about 115.3 million |
| Lotofácil, 15 of 25 | $1 / 3{,}268{,}760$ | about 2.27 million | about 7.53 million |

## Claims to treat with care

- **"Strategies beat randomness."** A formula about trials gives no way to choose the winning numbers. If draws are independent, the chance of each number stays the same in every draw.
- **The 1-2-3-4-5-6 debate.** Every combination has the same probability. A regular-looking ticket is unusual in shape, not in chance. Such a ticket matters for one practical reason: many players pick it, so a win would be shared.
- **Followers and Markov chains.** A Markov model can only help if one draw carries information about the next. Our tests found no such effect. See the studies in `reports/br/studies/`. In the blind baseline study, the pooled Markov results are not significant for Lotofácil ($p = 0.203$, $N = 133$ draws).

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Odds and trial counts | `engine/odds/` and `./p4lottery prize-ev` |
| Markov followers | `./p4lottery markov-table` and the `markov` strategy |
| A random baseline | `./p4lottery random-baseline` |
| Entropy of the draws | `./p4lottery entropy-scan` |
| Rank of a combination | Not found. The engine has no utility that maps a combination to its sequence number. Check before you add one. |
