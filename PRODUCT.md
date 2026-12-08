# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

p4lottery serves people who explore lotteries as mathematics, not as a way to get rich. Two personas matter for the Popperian Arena, and the Arena serves both equally:

- **Jimmy**, an informed strategic gambler. Curious, on a laptop or phone, in short sessions. The question he brings: "does my favorite blend actually beat pure chance?"
- **Ky**, a hard-core CLI-first power user. Runs leagues through automation (schedule, webhook, CLI, MCP, SSE) and looks at standings and results rather than playing every round by hand.

Elena (weekend syndicate organizer, mobile Safari) uses the wider PWA and is not the Arena's primary player.

## Product Purpose

The Popperian Arena is the zero-money game surface of the observatory. A player states a "lens" (a strategy or blend), and the Arena tries to refute it against a pure-random baseline. Success is understanding, such as seeing that pure randomness forms patterns, and not winning money. Four loops are real:

- **Blind Taste Test.** Two unlabeled tickets (ALPHA and BETA), the player picks one, then reveals which lens made which.
- **League seasons.** Lenses compete on paper tickets across future official draws. Standings update after each draw.
- **Solo falsifier (Devil's Advocate).** A Monte Carlo run tries to refute a stated lens against random.
- **Pattern hunt (Pattern-in-Randomness).** The player inspects streaks and clusters in pure random draws.

## Positioning

A lottery game that is built to be honest about its own result. Pure random is always a peer in the standings, the Arena never claims better odds, and "the lens did no better than chance" is a celebrated outcome. A neighboring product that sells predictions or tips cannot truthfully copy this.

## Operating Context

- Official draws happen on each game's cadence. League standings change only after official results sync.
- Benches use 100 historical draws and Monte Carlo runs (10k typical). Heavy jobs run in a Web Worker with progress and cancel, with an adaptive mobile cap.
- The PWA works offline from a cached archive. League state must survive offline use. Storage backend is an open decision (SQLite or JSON/TOML session files, spike CAP-6).
- Ky's runs arrive by automation. Results appear for later reading, they do not take over the screen.
- The same game must make sense in a terminal (`tui/`, TypeScript) and in the web PWA (`web/`, React/TypeScript). The new design is for the web PWA route and must carry to the terminal.

## Capabilities and Constraints

- Zero money: no real-money wagers, no deposits, no operator or affiliate links.
- Banned everywhere: predatory casino cues (countdowns, gold coins), auto-playing audio or confetti on hits, "bet again" nudges, infinite scroll on draw ledgers, hover-only critical info on touch, modal stacks deeper than one level.
- Math-honesty floor: equal-probability reminders stay visible. No claim of higher single-ticket odds. Pure Random is pinned as a peer row. Lens names stay masked (ALPHA and BETA) until the player reveals or an official draw syncs.
- Guardrails stay: fun budget, Dome Shutter Cool-Down card, voluntary lockout. The Paper League stays open when real-ticket generation is locked.
- Must work across game archetypes via `DrawRules` (Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26, Lotomania 00-99, and others).
- Zero PII in any stored, exported or shared artifact.
- The Arena offers selectable display themes (user request, 2026-12-08): Teletext (default), Game Record, Collider and Moiré. A theme changes how the Arena looks, not what it does or how its guardrails behave.
- The Arena is not implemented in code yet. League persistence is undecided.

## Brand Commitments

- Name: p4lottery. Voice: warm, curious, witty, mathematically honest, like a friendly science-museum curator. Never hype, never scolding.
- The user wants the Arena to look different from the current Warm Observatory identity (stated 2026-12-08). This is a binding direction for this surface, not yet a chosen look.

## Evidence on Hand

- Spec and flows: `EXPERIENCE.md` (Flow 2, Component Patterns, State Patterns) and `_bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md`.
- Existing reference: `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/desktop_popperian_arena_devil_s_advocate/` (screen.png, code.html). It is a dense research dashboard (ledger table, density chart, verdict card).
- Not available: any Arena code, real league data, measured player behavior, or pilot results. Do not invent them.

## Product Principles

1. Honesty is the game. A result of "no better than chance" must feel like a reveal worth having, not a loss.
2. Zero money, always. Fun comes from curiosity, suspense and craft, not from stakes.
3. Pure random is a player, not a footnote.
4. Calm over spectacle. Suspense is allowed, manipulation is not.
5. One game, every surface: web first, and it must carry to a terminal.

## Accessibility & Inclusion

WCAG 2.2 AA. Every color cue pairs with text or shape. Full keyboard parity, visible focus rings. `prefers-reduced-motion` respected, including the Blind Taste Test reveal. RTL and localized numerals, with ball numbers and odds kept left-to-right. Screen readers get live announcements for recalculation and reveal.
