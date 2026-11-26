# 🚀 Release & Distribution Guide (`p4lottery`)

> Official engineering guide for packaging, compiling native binaries, and automating **p4lottery** distribution via GitHub Releases.

---

## 🧭 Overview

The **p4lottery** project provides two distribution channels so end users and operators can run the application **without cloning the source repository or configuring a Python development environment**:

1. **Standalone Executables (Desktop GUI / PySide6)**:
   - Packaged with **PyInstaller** (`packaging/lottery-desktop.spec`).
   - Bundle an embedded Python interpreter, the Qt6 graphical interface, the local DuckDB analytical engine, and all required dependencies.
   - Native binaries for **Windows** (`p4lottery.exe`), **Linux**, and **macOS**.

2. **Universal Python Packages (CLI / Terminal)**:
   - Wheel (`.whl`) and Source Distribution (`.tar.gz`).
   - Allow installing the `p4lottery` CLI command globally via `pipx` or `pip install`.

---

## 🏗️ CI/CD Pipeline Architecture

The build and publishing workflow is orchestrated by GitHub Actions in [`.github/workflows/build-desktop.yml`](../../.github/workflows/build-desktop.yml):

```mermaid
flowchart TD
    trigger["Trigger: Tag Push (v*) or Manual Run (workflow_dispatch)"]

    subgraph matrix_build["Job 1: Parallel Build Matrix (build)"]
        win["Windows Latest<br/>PyInstaller → dist/p4lottery.exe<br/>7z → p4lottery-windows.zip"]
        lin["Ubuntu Latest<br/>PyInstaller → dist/p4lottery<br/>zip → p4lottery-linux.zip"]
        mac["macOS Latest<br/>PyInstaller → p4lottery.app<br/>zip → p4lottery-macos.zip"]
    end

    subgraph smoke_test["Automated Smoke Tests"]
        test_lin["Headless Qt Offscreen Smoke Test (Linux)"]
        test_mac["Headless Qt Offscreen Smoke Test (macOS)"]
    end

    subgraph publish_release["Job 2: Atomic Publish (release)"]
        build_wheel["Build Python Wheel & sdist (.whl, .tar.gz)"]
        gather_artifacts["Download all compiled zips"]
        gh_release["gh release create / upload<br/>Auto-generated Release Notes"]
    end

    trigger --> win
    trigger --> lin
    trigger --> mac

    lin --> test_lin
    mac --> test_mac

    win --> gather_artifacts
    test_lin --> gather_artifacts
    test_mac --> gather_artifacts
    trigger --> build_wheel

    build_wheel --> gh_release
    gather_artifacts --> gh_release
```

---

## 📋 How to Publish a New Release (Step by Step)

### 1. Update the Version in Project Files
Before creating a tag, ensure the version number is aligned in the following files:
- `pyproject.toml`:
  ```toml
  [project]
  version = "0.0.1"
  ```
- `engine/__init__.py`:
  ```python
  __version__ = "0.0.1"
  ```

### 2. Run the PII Guardrail Check (Mandatory)
Run the strict security check to ensure no personal data is being committed:
```bash
python3 scripts/check_no_pii.py
```

### 3. Commit and Push to `main`
```bash
git add pyproject.toml engine/__init__.py packaging/lottery-desktop.spec .github/workflows/build-desktop.yml README.md docs/
git commit -m "chore(release): prepare release v0.0.1"
git push origin main
```

### 4. Create and Push the Git Tag
```bash
# Create an annotated or lightweight tag
git tag v0.0.1

# Push the tag to the remote repository
git push origin v0.0.1
```

> **Automatic Trigger**: GitHub detects the `v0.0.1` tag, runs all 3 runners (Windows, Linux, and macOS), executes the headless smoke tests, and attaches all `.zip` and `.whl` artifacts to the official Release.

---

## 🎛️ Manual Trigger via Web UI (Without a Local Tag)

To build or test a release directly from the GitHub interface:
1. Open the repository on GitHub.
2. Navigate to the **Actions** tab.
3. In the left sidebar, select **Build and Release Desktop App**.
4. Click **Run workflow**:
   - If you provide a tag (e.g., `v0.0.1`), the Release will be created and all artifacts published.
   - If left blank, the binaries are generated only as temporary test artifacts for internal download.

---

## 📦 Generated Artifacts & End-User Instructions

Each public release publishes the following files on the [GitHub Releases](https://github.com/OAL-Logic/prediction-engine-lottery/releases) page:

| File | Description | End-User Instructions |
|---|---|---|
| `p4lottery-windows.zip` | Standalone Windows Binary | Extract the zip archive and double-click `p4lottery.exe`. |
| `p4lottery-linux.zip` | Standalone Linux Binary | Extract and run `./p4lottery` from a terminal or app launcher. |
| `p4lottery-macos.zip` | macOS App Bundle | Extract and open `p4lottery.app`. |
| `lottery_engine-*-py3-none-any.whl` | Universal Python Package | Install with `pipx install <whl-url>` or `pip install <whl-url>`. |

---

## 🔧 Maintaining the PyInstaller Spec

The PyInstaller configuration file is located at:
[`packaging/lottery-desktop.spec`](../../packaging/lottery-desktop.spec)

Key maintained settings:
- **`datas`**: Bundles the `data/` directory with `registry.yaml` catalogs, SQLite/DuckDB databases, and `astropy` astronomical tables.
- **`hiddenimports`**: Dynamically collects all `engine` and `desktop` submodules so CLI commands, strategies, and filters are not accidentally excluded.
- **`console=False`**: Prevents empty terminal windows from staying open on Windows/macOS when launching the desktop GUI.
