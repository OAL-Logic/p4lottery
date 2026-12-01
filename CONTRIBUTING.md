# Contributing to p4lottery

Thank you for your interest in p4lottery. This guide shows how to set up the project, which rules to follow, and how to send a change.

## Before You Start

- Lottery draws are independent random events. Do not claim that a strategy beats chance without significant out-of-sample evidence. State the sample size $N$ and the test that you used.
- Read [`AGENTS.md`](AGENTS.md). It holds the full project rules.
- Do not open a public issue for a security problem. See [`SECURITY.md`](SECURITY.md).

## Set Up

```bash
git clone https://github.com/OAL-Logic/p4lottery.git
cd p4lottery
pip install -e ".[dev]"                 # pytest, ruff, mypy
git config core.hooksPath .githooks     # once per clone
python3 -m pytest                       # test suite
```

The first run of `./p4lottery` also creates a `.venv` and installs the project.

## Project Rules

1. **One CLI.** `./p4lottery` is the only CLI. Add each feature inside `engine/` and expose it through the CLI. Do not add a standalone entry point. See the [CLI Policy](docs/agents/cli-policy.md).
2. **Any game.** Read the pool size, the pick count, and the bonus rules from `DrawRules`. Do not hard-code 60, 6, or 1-based numbers. Test each new or changed feature on at least 3 game types. For example, use Mega-Sena 6/60, Lotofácil 15/25, and Powerball 5/69 + 1/26. See [Game Compatibility](docs/agents/game-compatibility.md).
3. **Jurisdiction code.** Keep country rules, APIs, and dispatchers in `engine/adapters/<country_code>/` or in their own dispatcher module.
4. **No personal data.** Never commit a real name, birth date, ID, address, or account. Use the mocks `JOHN DOE` and `1990-01-01` in code, tests, and examples. Pass real values at run time or keep them in git-ignored `*.local.yaml` files. Add real names to your private `.pii-blocklist.local`. See the [PII Policy](docs/agents/pii-policy.md).
5. **Strategy tiers.** Fringe and esoteric theories stay in tier `fun` and are opt-in. Production presets never include a `fun` strategy. `python3 scripts/check_popperian_governance.py` enforces this rule (ADR-0005). To move a strategy out of `fun`, show significant out-of-sample evidence.
6. **Reports.** Put reports in `reports/<country_code>/<game_slug>/`. See the [Reports Policy](docs/agents/reports.md).
7. **Documentation style.** Write core documents in English, in ASD-STE100 Simplified Technical English. Use active voice, at most 20 words in a procedural sentence, and at most 25 words in a descriptive sentence. Run `vale <file>` before you commit. See the [Documentation Style](docs/agents/documentation-style.md) guide.
8. **Line endings.** The repository mixes LF and CRLF files. Do not convert the line endings of an existing file. When a script rewrites a file, read and write bytes. See `.gitattributes`.

## Tests

- For a bug fix, write a failing test first. Then fix the code.
- A test must not change files under `data/` or `tuned/`. Use `tmp_path` and point the storage to it.
- Run `python3 -m pytest` before you send a change. CI runs the PII check, the governance check, a set of governance tests, and the web edition build and tests.

## Send a Change

1. Branch from `main`. The `main` branch requires a pull request.
2. Start the commit subject with a Conventional Commit type and an optional scope, for example `fix(api): ...`, `feat(cycle): ...`, or `docs(readme): ...`. Use `feat`, `fix`, `docs`, `chore`, or `refactor`. Explain why in the body.
3. Add an entry under `[Unreleased]` in [`CHANGELOG.md`](CHANGELOG.md) for each change that a user can see.
4. Let the Git hooks run. `pre-commit` runs the PII check, the governance check, and Vale on staged core documents. Do not bypass them with `--no-verify`.
5. Open a pull request. Describe the change, the tests that you ran, and the games that you tested. Link the issue.

## Report a Bug or Request a Feature

Use the issue templates: [Bug report](.github/ISSUE_TEMPLATE/bug_report.md) and [Feature request](.github/ISSUE_TEMPLATE/feature_request.md).

## License

By contributing, you agree that your contribution falls under the project [MIT license](LICENSE).
