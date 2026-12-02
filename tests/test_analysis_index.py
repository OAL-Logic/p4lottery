"""
Analysis Index Helper Tests 📒
==============================
`daily --export-md` and `suggest --export-md` add a line to
`docs/analysis-index.md` next to the folder of the export. For an export in
`/tmp` that folder is `/docs`, which the user cannot create. The command used to
fail with PermissionError after it had written the export file.
"""

from __future__ import annotations

from engine.cli.utils import append_analysis_index


def test_index_is_created_and_extended(tmp_path):
    export = tmp_path / "reports" / "analysis.md"
    export.parent.mkdir()
    export.write_text("x", encoding="utf-8")

    index = append_analysis_index(export, "2026-01-01", "Mega-Sena")
    append_analysis_index(export, "2026-01-02", "Lotofácil")

    assert index == tmp_path / "docs" / "analysis-index.md"
    lines = index.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# Lottery Analysis Index"
    assert lines[-2:] == [
        "| 2026-01-01 | Mega-Sena | [[analysis.md]] |",
        "| 2026-01-02 | Lotofácil | [[analysis.md]] |",
    ]


def test_unwritable_index_folder_does_not_raise(tmp_path):
    export = tmp_path / "reports" / "analysis.md"
    export.parent.mkdir()
    (tmp_path / "docs").write_text("a file blocks the folder", encoding="utf-8")

    assert append_analysis_index(export, "2026-01-01", "Mega-Sena") is None
