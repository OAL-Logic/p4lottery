"""
StatsTable Tests 📋
===================
`StatsTable` replaces the QTableWidget of the analysis tab. Repeated refills of
the QTableWidget corrupted the heap. These tests check the small API that the
tab uses, and a refill loop that used to kill the process.
"""

from __future__ import annotations

import sys

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QTableWidgetItem

from desktop.src.widgets.stats_table import StatsTable


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication(sys.argv)


def test_rows_columns_headers_and_text(qapp):
    table = StatsTable()
    table.setColumnCount(3)
    table.setHorizontalHeaderLabels(["A", "B", "C"])
    table.setRowCount(2)
    table.setItem(1, 2, QTableWidgetItem("x"))
    model = table.model()
    assert (table.rowCount(), table.columnCount()) == (2, 3)
    assert [model.headerData(i, Qt.Horizontal) for i in range(3)] == ["A", "B", "C"]
    assert model.index(1, 2).data() == "x"
    assert table.item(1, 2).text() == "x"
    assert table.item(0, 0) is None


def test_foreground_before_and_after_set_item(qapp):
    table = StatsTable()
    table.setColumnCount(2)
    table.setRowCount(1)
    early = QTableWidgetItem("early")
    early.setForeground(QColor("#ff0000"))
    table.setItem(0, 0, early)
    table.setItem(0, 1, QTableWidgetItem("late"))
    table.item(0, 1).setForeground(QColor("#00ff00"))
    model = table.model()
    assert model.index(0, 0).data(Qt.ForegroundRole).color().name() == "#ff0000"
    assert model.index(0, 1).data(Qt.ForegroundRole).color().name() == "#00ff00"


def test_shrinking_drops_cells_and_headers(qapp):
    table = StatsTable()
    table.setColumnCount(3)
    table.setHorizontalHeaderLabels(["A", "B", "C"])
    table.setRowCount(3)
    table.setItem(2, 2, QTableWidgetItem("gone"))
    table.setRowCount(0)
    table.setColumnCount(0)
    assert (table.rowCount(), table.columnCount()) == (0, 0)
    table.setColumnCount(3)
    table.setRowCount(3)
    assert table.item(2, 2) is None
    assert table.model().headerData(0, Qt.Horizontal) is None


def test_cell_clicked_signal(qapp):
    table = StatsTable()
    table.setColumnCount(1)
    table.setRowCount(1)
    seen = []
    table.cellClicked.connect(lambda r, c: seen.append((r, c)))
    table.clicked.emit(table.model().index(0, 0))
    assert seen == [(0, 0)]


def test_refill_loop_survives(qapp):
    """The QTableWidget version died within a few hundred refills of 25 x 4 cells."""
    table = StatsTable()
    for i in range(1500):
        table.setRowCount(0)
        table.setColumnCount(0)
        table.setColumnCount(4)
        table.setRowCount(25)
        for r in range(25):
            for c in range(4):
                table.setItem(r, c, QTableWidgetItem(f"{i}-{r}-{c}"))
            for c in range(4):
                table.item(r, c).setForeground(QColor("#abcdef"))
    assert table.item(24, 3).text() == "1499-24-3"
