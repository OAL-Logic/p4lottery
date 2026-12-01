# Third-Party Notices

p4lottery is licensed under the [MIT license](LICENSE). That license covers only the code, tests, and documentation that this project wrote. This file lists the third-party material that the repository or a release can contain. It states what we verified and what we did not.

## Qt for Python (PySide6)

- The desktop edition needs PySide6 (extra `desktop`). The project installs it from PyPI.
- PySide6 is available under `LGPL-3.0-only`, `GPL-2.0-only`, `GPL-3.0-only`, or a commercial license.
- The desktop release is a PyInstaller `--onedir` build. The Qt libraries stay as separate files in the build folder, so a user can replace them.
- Qt license texts and sources: <https://www.qt.io/licensing>.

## Python Dependencies

We read the license metadata of 26 of the 33 declared packages (core and optional) in the project environment.

- **Permissive licenses**: MIT, BSD, Apache-2.0, and PSF. Examples: `numpy`, `scipy`, `pandas`, `matplotlib`, `duckdb`, `seaborn`.
- **PySide6**: see the section above.
- **Not verified here**: `catboost`, `lightgbm`, `pyinstaller`, `pytorch-crf`, `tabpfn`, `timesfm`, and `xgboost`. Read their licenses before you redistribute a build that bundles them. Check `tabpfn` and `pyinstaller` first.

## Go and JavaScript Dependencies

The Go gateway (`gateway/go.mod`) and the JavaScript projects (`web/`, `app/`, `tui/`) have their own dependencies. We did not audit their licenses.

## Agent Skills (`.agents/skills/`)

The folder holds 307 skills. Nine are project skills (`lottery-*`). The others come from third parties and keep their own terms.

- 13 skills have their own `LICENSE` file.
- In the `SKILL.md` files, the `license:` field is: MIT (59), Apache-2.0 (30), BSD-3-Clause (16), BSD-2-Clause (2), GPL (5), `Unknown` (13), another value (14), and missing (168).
- **Other values**: Variants of BSD, links to the upstream license file, `depmap` (CC-BY-4.0), `fluidsim` (CeCILL), `imaging-data-commons` (MIT for the skill, with separate terms for the data), `matlab` (MATLAB is proprietary, Octave is GPL), and `rowan` ("Proprietary (API key required)").
- **GPL skills**: `bioservices` (GPLv3), `cobrapy` (GPL-2.0), `etetoolkit` (GPL-3.0), `pathml` (GPL-2.0), and `scikit-survival` (GPL-3.0). Their terms apply to those skills only.
- **`Unknown` license**: `benchling-integration`, `biopython`, `cellxgene-census`, `dnanexus-integration`, `glycoengineering`, `gtars`, `labarchive-integration`, `latchbio-integration`, `omero-integration`, `opentrons-integration`, `phylogenetics`, `primekg`, and `protocolsio-integration`.
- **Not included**: The `docx`, `pdf`, `pptx`, and `xlsx` skills of Anthropic. Their license is "All rights reserved" and does not allow redistribution. The repository ignores them. Install them from the original source.

Read the license of a skill before you copy it out of this repository.

## Data Files

- **`data/drawings/`**: 308 draw-history files for many lotteries. The source and the terms of use of these files are not documented. Treat them as third-party data until someone records the source.
- **`data/inspections/`**: Draw results that the `fetch` command downloads from the public result services of the lottery operators. We did not review the terms of use of those services.

## Research Notes

`docs/research/discovery/` holds our own-words summaries of third-party web pages. The repository does not store the pages. The notes list each page by site, title, and clip date.

## Contact

To report a licensing problem, follow [`SECURITY.md`](SECURITY.md) and mark the report as a licensing issue.
