# Third-Party Notices

p4lottery is licensed under the [MIT license](LICENSE). That license covers only the code, tests, and documentation that this project wrote. This file lists the third-party material that the repository or a release can contain. It states what we verified and what we did not.

## Qt for Python (PySide6)

- The desktop edition needs PySide6 (extra `desktop`). The project installs it from PyPI and does not modify it.
- PySide6 is available under `LGPL-3.0-only`, `GPL-2.0-only`, `GPL-3.0-only`, or a commercial license.
- The desktop release is a PyInstaller `--onedir` build. The Qt libraries stay as separate files in the build folder, so a user can replace them.
- The app imports only `QtCore`, `QtGui`, `QtWidgets`, and `QtPrintSupport` (and `QtSvg` and `QtOpenGL` as hidden imports). It does not import Qt WebEngine or Qt PDF.
- Qt license texts and sources: <https://www.qt.io/licensing>. The PySide6 source for each version is on <https://pypi.org/project/PySide6/>.

**Release bundle**: The desktop release archive holds `LICENSE`, `THIRD_PARTY_NOTICES.md`, and a `licenses/` folder with the full texts of the LGPL-3.0 and the GPL-3.0. `licenses/GPL-3.0.txt` and `licenses/LGPL-3.0.txt` are verbatim copies of the Free Software Foundation texts, from the Debian `base-files` package (`/usr/share/common-licenses/`). The spec `packaging/lottery-desktop.spec` excludes `PySide6.QtWebEngine*` and `PySide6.QtPdf*`. It also drops the `libQt6Pdf` library that the `libqpdf` image plugin pulls in. A local Linux build with PyInstaller 6.22.3 on 2026-12-01 gave a bundle with no Qt WebEngine or Qt PDF file, and the app started. No CI build of the spec has run yet. Check the archive of the first release.

## Python Dependencies

We read the license metadata of the transitive closure of the declared packages (core and optional extras): 129 installed packages. We read the PyPI metadata of 7 more that are not installed here.

- **Strong copyleft**: only `pyinstaller`, a build tool. Its license is GPL-2.0-or-later with a special exception that allows you to use PyInstaller to build and distribute non-free programs, including commercial ones. The frozen app is not covered by the GPL. `pyinstaller-hooks-contrib` carries GPLv2 and Apache classifiers.
- **LGPL**: PySide6 and its Qt libraries (see above).
- **MPL-2.0, which is copyleft at file level**: `certifi`, `tqdm`, and `pathspec` (a development tool). You can use an unmodified MPL package. A change to one of its files must be shared under the MPL.
- **Permissive**: all other packages (MIT, BSD, Apache-2.0, and PSF). PyPI states Apache-2.0 for `catboost`, `tabpfn`, `timesfm`, and `xgboost`, and MIT for `pytorch-crf`.
- **Not stated**: the PyPI metadata of `lightgbm` names no license. Read its repository.
- **Model weights**: `tabpfn` and `timesfm` download model weights. We did not check whether the weights carry terms that differ from the code license. Read them before you redistribute a build that ships weights.
- **System packages**: the project virtual environment can show Ubuntu system packages such as `python-apt` (GPL) and `PyGObject` (LGPL). They are not dependencies of p4lottery and no spec bundles them.

## Go and JavaScript Dependencies

- **Go gateway** (`gateway/go.mod`, read from the module cache): BSD-3-Clause (`circl`, `ajg/form`, `x/crypto`, `x/sys`), MIT (`chi`, `httprate`, `render`, `cpuid`), BSD (`xxh3`), and ISC (`nhooyr.io/websocket`).
- **`web/`**: 373 packages read in `node_modules`. The only copyleft package is `lightningcss` (MPL-2.0), a build tool.
- **`app/`**: 8 packages read, with no copyleft license.
- **`tui/`**: its `node_modules` folder is empty here, so we did not audit it.

## Agent Skills (`.agents/skills/`)

The folder holds 286 skills. Nine are project skills (`lottery-*`). The others come from third parties and keep their own terms.

- 13 skills have their own `LICENSE` file.
- In the `SKILL.md` files, the `license:` field is: MIT (70), Apache-2.0 (31), BSD-3-Clause (15), BSD-2-Clause (1), another value (9), and missing (160).
- **Other values**: Variants of BSD, links to the upstream license file, `depmap` (CC-BY-4.0), `imaging-data-commons` (MIT for the skill, with separate terms for the data), and `rowan` ("Proprietary (API key required)").
- **Not included (23 skills)**: The repository ignores them. They stay on disk for local use.
  - `docx`, `pdf`, `pptx`, and `xlsx` of Anthropic. Their license is "All rights reserved" and does not allow redistribution. Install them from the original source.
  - Five skills whose `license:` field names a GPL license: `bioservices`, `cobrapy`, `etetoolkit`, `pathml`, and `scikit-survival`. The field names the license of the Python library that the skill documents. The skill holds none of the library code.
  - Thirteen skills whose `license:` field says `Unknown`: `benchling-integration`, `biopython`, `cellxgene-census`, `dnanexus-integration`, `glycoengineering`, `gtars`, `labarchive-integration`, `latchbio-integration`, `omero-integration`, `opentrons-integration`, `phylogenetics`, `primekg`, and `protocolsio-integration`.
  - One skill whose `license:` field is `CC BY-NC-SA 4.0` (Non-Commercial and ShareAlike): `what-if-oracle`.

Read the license of a skill before you copy it out of this repository.

## Data Files

- **`data/drawings/`**: 308 draw-history files for many lotteries. The source and the terms of use of these files are not documented. Treat them as third-party data until someone records the source.
- **`data/inspections/`**: Draw results that the `fetch` command downloads from the public result services of the lottery operators. We did not review the terms of use of those services.

## Research Notes

`docs/research/discovery/` holds our own-words summaries of third-party web pages. The repository does not store the pages. The notes list each page by site, title, and clip date.

## Contact

To report a licensing problem, follow [`SECURITY.md`](SECURITY.md) and mark the report as a licensing issue.
