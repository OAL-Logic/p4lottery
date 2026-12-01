# 07. Product Pages and How to Read Them

Source pages: 4 pages. One is the overview of a commercial program (`SamLotto`). Three come from `saliu.com` and `software.saliu.com`. See the [index](README.md#source-index). These notes are written in our own words.

## What the pages are

- **A product overview.** The vendor presents its program as a full-featured tool for filtering, searching, analysis, and prediction. It lists quick number picking and wheeling systems among its features.
- **An author's history.** One `saliu.com` page tells how the author came to lottery analysis and answers a question about whether lotteries are rigged. It is a personal account with sales links.
- **A visual tutorial.** One page shows screens of a software package and says that the same windows apply to related programs by the same author.
- **A software catalog.** One page lists many programs and says that no other software offers as much. It compares price and content with other products.

## How to read such pages

These pages sell software. They are useful for vocabulary and for the list of ideas that exist. They are weak as evidence. Use this checklist:

1. **Out-of-sample proof.** Does the page show a test on draws that the method never saw? If not, the success rate is in-sample.
2. **Sample size.** Does it state $N$? A few dozen draws cannot separate a real effect from chance.
3. **Multiple comparisons.** How many methods did the author try? The best of many is often the best by luck.
4. **Falsifiability.** Could any result show that the method fails? A claim that no result can refute is not a result.
5. **Filtering versus prediction.** Removing tickets is not the same as predicting a draw. A filter keeps the chance of a ticket unchanged.
6. **Superlatives.** "Best", "most powerful", and "nothing comes close" are marketing words.

This checklist follows the project's own rules. See the Popperian governance in `docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md`.

## Closest p4lottery features

| Idea | Closest feature |
|---|---|
| Testing a claim blind | `./p4lottery backtest --prev` |
| Strategy tiers and falsification | `python3 scripts/check_popperian_governance.py` |
| Out-of-sample studies | `reports/br/studies/` |
