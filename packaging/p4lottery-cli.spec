# PyInstaller spec for the standalone canonical `p4lottery` CLI (`engine/cli/main.py`).
#
# Build (from the repo root, with core dependencies + pyinstaller installed —
# `pip install -e ".[packaging]"`):
#   pyinstaller packaging/p4lottery-cli.spec --distpath dist --workpath build --noconfirm
#
# Produces a --onedir bundle at `dist/p4lottery/` containing the executable
# `p4lottery` (Linux/macOS) or `p4lottery.exe` (Windows) alongside `_internal/`.
# `--onedir` is used intentionally instead of `--onefile` so startup is fast and
# native extensions (numpy, scipy, pandas, duckdb, astropy) are not re-extracted
# into a temporary directory on every CLI invocation.
#
# Desktop GUI (`PySide6`, `desktop`, `cockpit`, `matplotlib`, `seaborn`) and heavy
# deep-learning / foundation-model dependencies (`torch`, `nvidia`, `cuda`,
# `timesfm`, `tabpfn`) are explicitly excluded to keep the CLI distribution lean
# and cross-platform.
#
# See `engine/_paths.py` for how the frozen CLI locates bundled `data/` and
# `engine/i18n/locales/` via `sys._MEIPASS` at runtime.

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None
REPO_ROOT = Path(SPECPATH).resolve().parent

# Excluded engine subpackages that require torch / foundation-model weights.
_EXCLUDED_ENGINE_PREFIXES = (
    "engine.strategies.deep",
    "engine.strategies.foundation",
)


def _include_engine_submodule(name: str) -> bool:
    return not any(
        name == prefix or name.startswith(prefix + ".")
        for prefix in _EXCLUDED_ENGINE_PREFIXES
    )


# CLI commands, adapters, filters, and statistical/fun/ML strategies are loaded
# dynamically via lazy imports, importlib, and registry maps. Collect all non-deep
# `engine` submodules unconditionally so nothing drifts silently at runtime.
hiddenimports = (
    collect_submodules("engine", filter=_include_engine_submodule)
    + collect_submodules("rich._unicode_data")
    + [
        "duckdb",
        "typer",
        "rich",
        "yaml",
        "httpx",
    ]
)

# Bundle only the runtime non-Python assets required by core CLI commands
# (registry, pricing tables, offline global draw files, i18n locale catalogs,
# and astropy data tables) — never ephemeral reports or scratch HTML/PDFs.
datas: list[tuple[str, str]] = []

for rel_file, dest_dir in (
    ("data/registry.yaml", "data"),
    ("data/pricing_and_multiple_bets.yaml", "data"),
):
    src = REPO_ROOT / rel_file
    if src.exists():
        datas.append((str(src), dest_dir))

drawings_dir = REPO_ROOT / "data" / "drawings"
if drawings_dir.is_dir():
    datas.append((str(drawings_dir), "data/drawings"))

locales_dir = REPO_ROOT / "engine" / "i18n" / "locales"
if locales_dir.is_dir():
    datas.append((str(locales_dir), "engine/i18n/locales"))

datas += collect_data_files("astropy")  # IERS / leap-second tables
try:
    datas += collect_data_files("certifi")  # CA bundle for httpx TLS requests
except Exception:
    pass

excludes = [
    # Desktop GUI & plotting stack (not needed by headless CLI)
    "PySide6",
    "shiboken6",
    "PyQt5",
    "PyQt6",
    "tkinter",
    "_tkinter",
    "desktop",
    "cockpit",
    "matplotlib",
    "seaborn",
    "plotly",
    "PIL",
    # Heavy deep-learning, GPU/CUDA, and foundation-model stacks
    "torch",
    "torchvision",
    "torchaudio",
    "torchcrf",
    "pytorch_crf",
    "nvidia",
    "cuda",
    "cusparselt",
    "triton",
    "timesfm",
    "tabpfn",
    "tensorflow",
    "keras",
    "jax",
    # Dev / test / notebook tooling
    "pytest",
    "mypy",
    "ruff",
    "IPython",
    "jupyter",
    "notebook",
]

a = Analysis(
    [str(REPO_ROOT / "engine" / "cli" / "main.py")],
    pathex=[str(REPO_ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="p4lottery",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="p4lottery",
)
