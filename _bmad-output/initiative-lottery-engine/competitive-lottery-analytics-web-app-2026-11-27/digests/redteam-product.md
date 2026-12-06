# Red-Team Skeptic Digest 1: Product / Market Bear Case

**Target Conclusion:** *"Building a free, open-source, mathematically honest, multi-language global lottery analytics & wheeling static web app on GitHub Pages fills an underserved market gap left by outdated Windows desktop tools and hype-driven subscription sites."*

## Contrary Evidence
1. **Illusion of control & gambler's fallacy:** Lottery players are heavily driven by illusion of control (preferring self-picked/analyzed numbers) and gambler's fallacy; interactive charts/filters can amplify perceived agency rather than rational optimization. (NIH/PMC, accessed `2026-11-27`, high, academic)
2. **The "Game-Bias Paradox":** Probability education tools using games of chance often inadvertently *reinforce* cognitive biases via small-sample streaks unless tightly scaffolded, and proving negative EV rarely converts habitual players into retained users. (IJLT, accessed `2026-11-27`, medium-high, academic)
3. **Existing free web wheeling competitors:** Free browser-based wheeling builders already exist for Powerball, EuroMillions, and international matrices (e.g., `lottoexpert.net`, Lotto-Lotto, RandomGen), narrowing the "underserved gap" claim. (LottoExpert, accessed `2026-11-27`, medium-high, competitor)
4. **GitHub Pages anti-gambling spam false-positive risk:** GitHub actively enforces AUP against gambling/casino SEO spam on `*.github.io`; combined with 1 GB / 100 GB/mo caps, a multi-language lottery site risks spam-filter scrutiny if not clearly framed as open-source math/education. (GitHub Docs, accessed `2026-11-27`, high, platform policy)
5. **Google Ads/AdSense ban on `*.github.io` gambling-adjacent tools:** Google treats lottery calculators/generators as gambling-promoting content requiring per-country certification and explicitly rejects free subdomains (`*.github.io`). (Google Ads Help, accessed `2026-11-27`, high, platform policy)
6. **Regional regulatory friction (Brazil SPA/MF & UKGC):** Brazil Law No. 14,790/2023 + SPA/MF ordinances and UKGC LCCP / ASA CAP codes impose strict disclaimers, under-18 rules, and liability if tools link to operators or imply beating odds. (Mattos Filho; UK Gambling Commission, accessed `2026-11-27`, high, regulatory)
7. **Scraper rot graveyard:** Caixa Econômica Federal and many national lotteries lack formal public APIs; unofficial wrappers break repeatedly on DOM/SSL/Cloudflare/Akamai changes, causing 2018–2021 OSS repos to rot. (jsDelivr / `loterias-caixa` ecosystem, accessed `2026-11-27`, medium-high, ecosystem)

## Evidence Gaps
- No public cohort retention telemetry comparing honest vs. hype lottery web apps.
- No documented case study of a purely non-commercial math-only lottery tool being taken down by GitHub Pages (risk is policy/filter-derived).
