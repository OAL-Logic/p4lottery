# Red-Team Skeptic Digest 2: Technical Architecture Bear Case

**Target Conclusion:** *"A zero-backend GitHub Pages React + TypeScript + Web Worker + IndexedDB + scheduled GitHub Actions JSON data pipeline (avoiding Pyodide for core analytics) is a reliable, maintainable architecture for a global multi-jurisdiction lottery app."*

## Contrary Evidence
1. **Caixa WAF / cloud IP blocking:** Unofficial Caixa endpoints (`servicebus2.caixa.gov.br`, `loterias.caixa.gov.br`) sit behind enterprise WAFs blocking public cloud/datacenter IPs (including GitHub Actions) with `403 Forbidden` or timeouts. (Stack Overflow, accessed `2026-11-27`, medium, community_report)
2. **Akamai / Cloudflare bot management on global portals:** Major lottery portals deploy Akamai (`_abck`, `sensor_data`) and Cloudflare (`__cf_bm`) validating TLS/JA3 fingerprints and JS challenges, dropping automated HTTP cron fetchers with `403`. (ScrapeWise, accessed `2026-11-27`, medium, secondary_analysis)
3. **Safari/iOS WebKit ITP 7-day IndexedDB wipe:** WebKit ITP enforces a **7-day cap on all script-writable storage** (explicitly including IndexedDB, LocalStorage, SW caches), silently wiping saved tickets/presets if an iOS Safari user doesn't visit within 7 days — directly conflicting with weekly/bi-weekly lottery cadences. (WebKit Blog, accessed `2026-11-27`, high, primary_doc)
4. **GitHub Pages limits:** 100 GB/mo soft bandwidth cap (HTTP 429 risk on draw-night spikes), 1 GB hard site limit, 10-min deploy timeout. (GitHub Docs, accessed `2026-11-27`, high, primary_doc)
5. **GitHub Actions 60-day auto-disable:** Scheduled workflows in public repos auto-disable after 60 days of no repo activity (silent stall if upstream scraper failures stop commits). (GitHub Docs, accessed `2026-11-27`, high, primary_doc)
6. **GitHub Pages `404.html` SEO penalty:** Every deep link (`/pt-br/mega-sena`) returns HTTP `404 Not Found` before JS redirect, causing Googlebot Soft 404 / de-indexing. (`spa-github-pages`, accessed `2026-11-27`, high, community_report)
7. **`HashRouter` SEO penalty:** Google Search Central advises against `#` fragments for SPA navigation, recommending clean HTML5 History URLs (meaning multi-language SEO on GitHub Pages requires static pre-rendering/SSG per locale+game route). (Google Search Central, accessed `2026-11-27`, high, primary_doc)
8. **iOS Safari Jetsam Web Worker kills:** Moving heavy workloads into Web Workers does not escape per-tab `WebContent` memory caps; iOS Jetsam terminates the tab outright (uncatchable reload) when worker allocations/`postMessage` clones/WASM heaps spike. (WebKit Engineering, accessed `2026-11-27`, high, vendor_engineering)

## Evidence Gaps
- No peer-reviewed empirical studies quantifying dual-engine Python→TypeScript statistical drift defect rates.
- No specific court rulings/DMCA precedents for scraping factual lottery draw numbers.
- No quantitative mobile battery-drain benchmarks isolating JS Web Workers vs. Pyodide/WASM.
