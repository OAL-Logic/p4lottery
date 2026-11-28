---
name: 'lottery-analytics-web-pwa-validation-report'
target: 'ARCHITECTURE-SPINE.md'
date: '2026-11-28'
verdict: 'PASS (Post-Fix)'
lint_findings: 0
---

# Architecture Validation Report — `lottery-analytics-web-pwa`

## Gate Verdict: **PASS (Post-Fix)**

Three independent Reviewer Gate subagents audited `ARCHITECTURE-SPINE.md` in parallel on `2026-11-28` alongside deterministic linting (`lint_spine.py`). The initial audit surfaced **3 Critical**, **8 High**, **12 Medium**, and **8 Low** findings (0 Critical/High on live technology verification; 3 Critical + 4 High on adversarial unit-pair divergence; 4 High on rubric/operational completeness). **All 3 Critical, all 8 High, and the actionable Medium/Low findings were patched into `ARCHITECTURE-SPINE.md`**, logged to `.memlog.md`, and re-verified with `lint_spine.py` (`0` mechanical findings).

## Reviewer Scorecard

| Reviewer Lens | Initial Verdict | Critical | High | Medium | Low | Post-Fix Status | Full Review |
|---|---|---:|---:|---:|---:|---|---|
| **Deterministic Linter (`lint_spine.py`)** | PASS | 0 | 0 | 0 | 0 | **PASS** | — |
| **Tech & Version Reality-Check** | PASS WITH NOTES | 0 | 0 | 3 | 3 | **RESOLVED** | [review-tech-reality.md](reviews/review-tech-reality.md) |
| **Rubric Walker (Good-Spine Checklist)** | NEEDS FIXES | 0 | 4 | 5 | 3 | **RESOLVED** | [review-rubric.md](reviews/review-rubric.md) |
| **Adversarial Divergence Attack** | NEEDS FIXES | 3 | 4 | 4 | 2 | **RESOLVED** | [review-adversarial.md](reviews/review-adversarial.md) |

## Live Stack Verification (`2026-11-28`)

| Package / Runtime | Pinned Version | Live Status | Peer & Platform Compatibility |
|---|---|---|---|
| `node` | `>= 22.12.0` (`npm`) | Verified | Required intersection of `i18next@27` (`>= 22`) and `vite@8` (`20.19+ \|\| 22.12+`). |
| `vite` | `8.4.0` | Verified latest | Rolldown bundler; ESM-only; pairs with custom `vite build --ssr` + `react-dom/server` SSG. |
| `react` / `react-dom` | `19.3.1` | Verified latest | Peer-compatible with `react-i18next@18.0.3`. |
| `react-i18next` | `18.0.3` | Verified latest | Declares `react >= 18`, `i18next >= 27`. |
| `i18next` | `27.2.10` | Verified latest | Requires Node `>= 22`; supports TypeScript 5+. |
| `dexie` | `4.4.7` | Verified latest | Includes Safari missing-`indexedDB` hardening. |
| `vite-plugin-pwa` | `2.0.0` | Verified latest | Declares `vite: "^8.0.0"` peer support. |
| `pyodide` (Phase 2 opt-in) | `314.0.8` | Verified on npm | CPython 3.14 WebAssembly runtime; excluded from MVP bundle (`AD-9`). |

## Critical & High Resolution Ledger

| ID | Severity | Source | Hole Surfaced | Resolution in `ARCHITECTURE-SPINE.md` |
|---|---|---|---|---|
| **C-1** | Critical | Adversarial | Split draw hydration ownership (`storage` vs. `worker`) & stale same-game responses after CSV/JSON override | **AD-2 & AD-7:** `web/src/storage/` is sole loader; draws transfer once per `(gameSlug, datasetRevision)` via `INIT`; all RPC envelopes & Dexie `analyses` keys fence on `(gameSlug, datasetRevision)`. |
| **C-2** | Critical | Adversarial | Cross-archetype shape clash, 0-based vs. value-based bitsets, `br/dupla-sena` multi-draw monotonic collision, `matrixEras[]` overflow | **AD-3:** Canonical single `contestId` with `draws: DrawOutcome[]` and ordered `pools: number[][]` + `attributes`; 0-based bitset offset (`value - pool.minNumber`); `eraScope: 'active'` default; per-draw era lookup in `EVER_WON`/backtests. |
| **C-3** | Critical | Adversarial | SSG `dashboard` HTML vs. synchronous `?view=` / Dexie theme hydration mismatch + `/<repo>/` GitHub Pages subpath 404s | **AD-5 & AD-7:** All paths resolve via `import.meta.env.BASE_URL`; deterministic `dashboard` hydration before client-only `?view=`/`#v1=` overlays; `localStorage['p4_theme']` pre-paint mirror updated by `web/src/storage/`. |
| **H-1** | High | Adversarial | Dual slug leakage (`us/powerball` vs. `us-powerball`) causing 100% worker drops & broken reverse regex | **Consistency Conventions:** `<cc>/<game>` is sole canonical internal key; `<cc>-<game>` restricted to URL segments & flat filenames via `toUrlSlug()`/`fromUrlSlug()` against registered adapters. |
| **H-2** | High | Adversarial | GitHub Release browser CORS block & `CacheFirst` stale draw lock-in | **AD-6:** Locked single-commit orphan `data` branch ingested at Pages build time (never browser-fetched from Releases); tiered SW caching (`Precache` shell/fonts/rules, `NetworkFirst` draws, `CacheFirst` wheels). |
| **H-3** | High | Adversarial | Microtask yields starve `CANCEL` frames; unbounded FIFO slider backlog | **AD-2:** Mandatory macrotask yields (`setTimeout(0)` / `MessageChannel`) every `~40 ms`; latest-wins superseding for `RANK`/`GENERATE`; explicit `jobId`/`gameSlug` cancel for long jobs. |
| **H-4** | High | Adversarial | `CoveringDesignV1` 1-based vs. 0-based index, multi-pool attachment & missing-design crash | **AD-4:** 0-based indices (`0..v-1`), explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), disabled UI presets + recoverable `WHEEL_DESIGN_UNAVAILABLE` error. |
| **HIGH-1** | High | Rubric | Unresolved `"orphan data branch or Release asset"` fork in `AD-6` | **AD-6:** Locked single-commit force-pushed orphan `data` branch. |
| **HIGH-2** | High | Rubric | Unspecified Vite 8 SSG renderer, root `/` & `/<locale>/` routes, and `base` path | **AD-5:** Pinned Vite 8 SSR + `react-dom/server` prerender script emitting 56 routes (`/`, 5 `/<locale>/`, 50 `/<locale>/<game>/`) with `BASE_URL`. |
| **HIGH-3** | High | Rubric | Silent PWA precache boundary & Google Fonts CDN telemetry/offline risk | **AD-6 & AD-10:** Tiered SW caching + self-hosted `.woff2` `DESIGN.md` fonts (zero external font CDNs). |
| **HIGH-4** | High | Rubric | Silent **Environments** operational dimension | **Environments & CI Gates:** Added `local`, `ci`, and `production` table; explicitly deferred PR preview deploys. |

## Upstream Sync Recommendations

Because `AD-5` (Option B: `?view=<tool>` query routing on 56 SSG routes) and `AD-2`/`AD-3`/`AD-6` tightened contracts referenced in downstream documents, consider syncing:
1. [epics.md](file:///mnt/c/ws/lottery/_bmad-output/planning-artifacts/epics.md) (Epics 6–9 route strings `/<locale>/<game>/xray` → `/<locale>/<game>/?view=xray` and 56-route SSG count).
2. [SPEC.md](file:///mnt/c/ws/lottery/_bmad-output/specs/spec-lottery-analytics-web-app/SPEC.md) (adopt `ARCHITECTURE-SPINE.md` as a companion so downstream stories cite `AD-1`–`AD-11` directly).
