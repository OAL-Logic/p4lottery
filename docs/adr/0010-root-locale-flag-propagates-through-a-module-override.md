# ADR-0010: Root Locale Flag Propagates Through a Module Override

| Field         | Value                    |
| ------------- | ------------------------ |
| Status        | **Accepted**             |
| Date          | 2026-12-06               |
| Deciders      | Operator D (sole author) |
| Supersedes    | —                        |
| Superseded by | —                        |

---

## Context

The global option `--locale` (`-l`) sits on the root Typer callback `main_callback` in `engine/cli/main.py`. Every subcommand must read it. A subcommand can run after the root callback has returned.

The first design used `click.get_current_context(silent=True)` inside each subcommand to read the root option. Inside a subcommand under Typer's `CliRunner` this call returned `None`. The option was lost.

## Options Considered

### Option A — Read the Click context in each subcommand

- It adds no global state.
- It failed in tests: the context was `None` in subcommands.

### Option B — Pass the locale as a parameter to every command

- It is explicit.
- It changes the signature of every command and every function that calls `t()`.

### Option C — Module-level override in `engine.i18n`, restored on context close (chosen)

- `main_callback` calls `set_cli_locale_override(locale)`.
- It registers `ctx.call_on_close(_restore_locale)`. The callback resets both `_cli_locale_override` and `_current_locale` when the context closes.
- `resolve_locale` reads `cli_locale or _cli_locale_override`.

## Decision

Option C. The override is process-global state with a defined lifetime: set at the start of a command, reset when the Click context closes.

## Consequences

- The CLI runs one command for each process, so one global value is safe. Tests run many commands in one process and rely on the reset.
- A new entry point that skips `main_callback` does not get the override. Such an entry point must call `set_cli_locale_override` and register its own reset.
- Parallel threads that run commands in one process would share the value. The CLI does not do this today.
- The order of precedence stays: `--locale`, config, `P4_LOCALE`, game default, `LOTTERY_LOCALE` or `LANG`, `en`.
- Source: story 10.2 (commit `c24418f`). Requirement R1 of epic 10.
