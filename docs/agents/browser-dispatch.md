# Browser Dispatch & Playwright Automation Policy

This document defines the rules and operational boundaries for browser-based bet dispatching and automation within the project.

## 1. Browser Dispatchers (`engine/modules/dispatch/`)

For Caixa Loterias (`br/*`: Mega-Sena, Mega da Virada, Lotofácil, Quina, +Milionária, Dupla Sena, Dia de Sorte, Lotomania, Timemania, Super Sete, and Loteca), the repository provides `./p4lottery dispatch` (module `engine/modules/dispatch/caixa.py`) as the canonical browser automation tool.

When a user requests browser-based bet injection or Playwright automation for Caixa games:
- Use `./p4lottery dispatch`.
- Feed generated bets either by preparing an `apostas.json` file (`--file apostas.json`) or using built-in presets (`--interactive`, `--preset`).

### Game-specific JSON keys

- `mes_de_sorte` (Dia de Sorte): month number or name for each ticket.
- `especial` (Mega da Virada and other special draws): `true` selects the special draw tab.
- `time_do_coracao` (Timemania): club name as Caixa lists it, for example `SAO PAULO/SP`. This key is mandatory. The dispatcher skips a Timemania ticket if the club is not selected.
- `trevos` (+Milionária): the 2 trevos (1-6) of a simple bet. This key is mandatory. The dispatcher skips the ticket if a trevo is not selected.
- Super Sete tickets are lists of 7 digits (0-9), one for each column. The dispatcher clicks cell `n{digit * 7 + column}`. It checks that the cell shows the expected digit, that the mark is selected, and that the bet value is R$ 3,00. `concurso` is optional.
- Loteca tickets are lists of 14 marks, not numbers. A mark is `1`, `X`, or `2` for one column. Two symbols (`12`) make a double, and `1X2` makes a triple. The minimum bet is 13 simple marks and 1 double (R$ 4,00).
- `concurso` and `partidas` (Loteca): the expected contest number and `[team 1, team 2]` for each match. The dispatcher compares them with the page and skips the ticket if they differ.

Some pages open a tutorial dialog (`#abreTutorial`) on the first visit. The dialog blocks clicks on the bet slip. The dispatcher clicks its "Pular" button before it marks numbers.

Before the dispatcher adds a Loteca ticket to the cart, it checks these items on the page:

1. The contest number and the 14 team pairs.
2. The selected state of each mark.
3. The counters of simple, double, and triple marks.
4. The bet value (`#valoraposta`).

## 2. Assisted (Human-in-the-Loop) Architecture

The script is strictly **assisted** and human-supervised, not an autonomous bot:
- **Visible Browser (`headless=False`)**: Always runs visibly so the user has full oversight.
- **Persistent Session (`.scratch/browser_session`)**: Default `--profile-dir` path is `.scratch/browser_session`. It preserves browser session state locally without storing raw credentials in tracked source or config files.
- **Interactive Authentication & Check-Out**: The script pauses (`input()`) so the user can complete login, 2FA, and CAPTCHAs in the browser UI. It pauses again before final payment confirmation.
- **Zero Bypasses**: The script does not crack CAPTCHAs, bypass security gates, or execute payments autonomously. Its role is mechanical: accurately clicking the chosen numbers on the digital lottery slip to prevent human marking errors.

## 3. Jurisdiction Scoping

`engine/modules/dispatch/caixa.py` operates only against Caixa Econômica Federal's portal (`loteriasonline.caixa.gov.br`). Never use it for other jurisdictions (`us/*`, `eu/*`). Build a dedicated jurisdiction-specific dispatcher with the same human-in-the-loop safeguards before dispatching non-Caixa bets.

## 4. CLI Entry Point and Registry (`p4lottery dispatch`)

`./p4lottery dispatch --game <id>` resolves a dispatcher from the registry in `engine/modules/dispatch/__init__.py`. A jurisdiction code (`br`) selects its default. If you omit `--game`, the command uses `br`.

Useful commands:

- `./p4lottery dispatch --list`: show dispatchers, games, and game-specific options.
- `./p4lottery dispatch --game br/mega-sena --file apostas.json --dry-run`: validate bets without a browser.

Common options: `--file`, `--preset`, `--budget`, `--target-date`, `--time`, `--dry-run`, `--materialize`, `--dump-json`, `--profile-dir`, `--locale`. `scripts/playwright_caixa_universal.py` stays as a compatibility shim.

### Add a dispatcher

1. Create `engine/modules/dispatch/<code>.py` with a `Dispatcher` subclass (see `base.py`).
2. Set `jurisdiction`, `operator`, `game_ids`, and `supported_options`. Keep URLs, selectors, and prices in this module.
3. Implement `run(request)`. Obey the safeguards in section 2. Skip and report any ticket you cannot fill completely.
4. Add the instance to `_DISPATCHERS` in `engine/modules/dispatch/__init__.py`.
5. Check that the operator allows assisted number entry.
