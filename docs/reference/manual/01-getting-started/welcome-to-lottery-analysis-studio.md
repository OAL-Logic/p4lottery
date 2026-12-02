# Welcome to the Desktop Studio

The desktop studio is the graphical front end of p4lottery. It runs the same engine as the command line, so a result in one place matches the other.

## Start it

```bash
pip install -e ".[desktop]"
lottery-desktop              # or: python3 -m desktop.src.main
```

Load the draws of a lottery first: `./p4lottery fetch <lottery>`. The studio reads them from the local `data/` folder.

## The tabs

| Tab | What it does |
|---|---|
| Analysis | The statistical cockpit with 15 views of the draw history. See the [overview](../05-statistical-analysis/introduction-to-the-statistical-analysis-interface.md). |
| Database | An editable table of the stored draws. It supports inline edits and create, read, update, and delete operations. |
| EV | The expected-value matrix and the advantage principle. |
| Filters | The five-tier filter catalog, with an audit of what each filter eliminates, and an assistant. |
| Predict | The prediction center. Read the [evidence summary](../../../../README.md) before you rely on a prediction. |
| Telemetry | Live telemetry from the Go gateway. |
| Verification | A table of tickets that highlights the hits against a draw. |
| Wheeling | The wheel generator. See [wheeling systems](../04-wheeling-systems/how-to-use-ours-wheeling-systems.md). |

## Command line parity

Every tab uses modules of the `engine/` package. The command `./p4lottery cockpit` opens a separate operator cockpit. It is not this studio.

## Code

`desktop/src/` (the tabs are in `desktop/src/tabs/`).
