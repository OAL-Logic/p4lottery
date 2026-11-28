# Dimension 2: Competing Lottery Analysis Software Teardown (Round 1 — Researcher 1)

## 1. Findings as Claims
1. **Expert Lotto pricing:** Free restricted tier; $4.95 30-day trial; $79.95 lifetime license; ~$19.95/yr optional update renewals. (`expertlotto.com`, accessed `2026-11-27`, medium, `pricing`)
2. **Expert Lotto features:** Universal multi-game support, full/abbreviated/random wheeling, composable logical filters with historical back-testing, frequency tables (singles/pairs/triplets/positional), signature "History" trendline strategy, ticket checking, playslip printing. (`expertlotto.com`, accessed `2026-11-27`, high, `features`)
3. **Magayo Lotto pricing & fragmentation:** 80+ countries; Windows Pro $59.99 (1 PC) / $89.99 (2 PC) + Free tier; Android Pro $8.99/mo (separate); Web VIP Club for macOS/iOS/browser; $50–150/mo human email service. (`magayo.com`, accessed `2026-11-27`, medium, `pricing`)
4. **Magayo Lotto positioning:** Automated draw downloads, ticket checking, ball/last-digit/group frequency, key-ball selection, filters, "recommended ball pools" marketed to improve odds. (`magayo.com`, accessed `2026-11-27`, high, `positioning`)
5. **Lotto Pro pricing & Windows lock-in:** $24.95 one-time + optional $19.95/yr ($39.95/3yr) draw DB download renewals; strictly Windows-only (XP–11); 225+ built-in wheeling systems, beginner wizards, playslip printing, spending/ROI tracking. (`windowslotto.com`, accessed `2026-11-27`, medium, `pricing`)
6. **Lottery Post tiers:** Web-based 3-tier membership (Standard free, Gold paid, Platinum paid, login-gated pricing); community forums + Predictions Board (10/25/50 lines); Pick 3/4 *Deflate™* & *Inspector™*; Platinum full wheels & multi-state search. (`https://www.lotterypost.com/membership`, accessed `2026-11-27`, high, `features`)
7. **LottoWhiz 4G:** 30-day trial, $19.95 one-time; stats, trends, wheels, bet-slip printing. (`lottowhiz.com`, accessed `2026-11-27`, low, `pricing`)
8. **UX friction on commercial leaders:** Independent reviews (`lottojudge.com`) praise Expert Lotto's statistical depth/backtesting but criticize its clunky 2000s spreadsheet UI, steep learning curve, restrictive trial, and sluggish heavy filter runs. Magayo is praised for cleaner UI and game breadth, but criticized for Windows desktop lock-in and paywalled pro features. (accessed `2026-11-27`, medium, `sentiment`)
9. **Reddit consensus on honest math:** Across `r/Lottery`, `r/programming`, `r/SideProject`, `r/dataisbeautiful`, users reject "AI/ML prediction" claims as pseudoscience; indie developers explicitly add "does not predict" disclaimers; users value interactive probability education, ticket organization, and syndicate tracking. (`reddit.com`, accessed `2026-11-27`, high, `sentiment`)
10. **Open-source wheeling gap:** True combinatorial lottery wheeling OSS repos are sparse (e.g., `https://github.com/cpjust/Lotto` Python scripts); academic covering repositories like La Jolla Covering Repository (LJCR) & Lottodesigns provide optimal $(v,k,t)$ mathematical tables. (accessed `2026-11-27`, medium, `features`)

## 2. Leads for Round 2
- Verify La Jolla Covering Repository (LJCR) / Lottodesigns licensing & format for bundling optimal $(v,k,t)$ wheels in a static web app.
- Verify modern web-first competitors (Lotterycodex, BeatLottery) and direct Trustpilot/forum sentiment on draw-update friction.
