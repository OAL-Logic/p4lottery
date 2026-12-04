"""
Statistics table without Qt item objects 📋
===========================================
The analysis tab refills its table with up to a few hundred cells every time the
view changes. With QTableWidget, every cell is a QTableWidgetItem that the table
owns. In this environment (PySide6 6.10 and 6.12, Python 3.12) repeated refills of
that table corrupted the heap and killed the process after a few hundred calls.

`StatsTable` is a QTableView over a model that keeps plain Python text and colors,
so no Qt item is created per cell. It offers the small part of the QTableWidget API
that the analysis tab uses: setRowCount, setColumnCount, setHorizontalHeaderLabels,
setItem, item, rowCount, columnCount, and the cellClicked signal.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QTableView


class _CellRef:
    """What `StatsTable.item()` returns: a handle to one cell."""

    def __init__(self, model: "_StatsModel", row: int, col: int) -> None:
        self._model, self._row, self._col = model, row, col

    def text(self) -> str:
        return self._model.cell_text(self._row, self._col)

    def setForeground(self, color: Any) -> None:
        self._model.set_foreground(self._row, self._col, color)


class _StatsModel(QAbstractTableModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rows = 0
        self._cols = 0
        self._headers: list[str] = []
        self._text: dict[tuple[int, int], str] = {}
        self._fg: dict[tuple[int, int], QBrush] = {}

    # -- QAbstractTableModel interface ---------------------------------
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else self._rows

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else self._cols

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid():
            return None
        key = (index.row(), index.column())
        if role == Qt.DisplayRole:
            return self._text.get(key)
        if role == Qt.ForegroundRole:
            return self._fg.get(key)
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole and orientation == Qt.Horizontal and 0 <= section < len(self._headers):
            return self._headers[section]
        if role == Qt.DisplayRole and orientation == Qt.Vertical:
            return section + 1
        return None

    # -- helpers used by StatsTable ------------------------------------
    def resize(self, rows: int | None = None, cols: int | None = None) -> None:
        self.beginResetModel()
        if rows is not None:
            self._rows = max(0, rows)
        if cols is not None:
            self._cols = max(0, cols)
            self._headers = self._headers[: self._cols]
        for store in (self._text, self._fg):
            for key in [k for k in store if k[0] >= self._rows or k[1] >= self._cols]:
                del store[key]
        self.endResetModel()

    def set_headers(self, labels: list[str]) -> None:
        self.beginResetModel()
        self._headers = list(labels)
        self._cols = max(self._cols, len(self._headers))
        self.endResetModel()

    def set_cell(self, row: int, col: int, text: str, brush: QBrush | None = None) -> None:
        if 0 <= row < self._rows and 0 <= col < self._cols:
            self._text[(row, col)] = text
            if brush is None:
                self._fg.pop((row, col), None)
            else:
                self._fg[(row, col)] = brush
            index = self.index(row, col)
            self.dataChanged.emit(index, index)

    def cell_text(self, row: int, col: int) -> str:
        return self._text.get((row, col), "")

    def has_cell(self, row: int, col: int) -> bool:
        return (row, col) in self._text

    def set_foreground(self, row: int, col: int, color: Any) -> None:
        if isinstance(color, QBrush):
            brush = color
        else:
            brush = QBrush(color if isinstance(color, QColor) else QColor(color))
        self._fg[(row, col)] = brush
        index = self.index(row, col)
        self.dataChanged.emit(index, index, [Qt.ForegroundRole])


class StatsTable(QTableView):
    """A QTableView with the small QTableWidget API that the analysis tab uses."""

    cellClicked = Signal(int, int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._stats_model = _StatsModel(self)
        self.setModel(self._stats_model)
        self.clicked.connect(lambda index: self.cellClicked.emit(index.row(), index.column()))

    def rowCount(self) -> int:  # noqa: N802 - Qt naming
        return self._stats_model.rowCount()

    def columnCount(self) -> int:  # noqa: N802
        return self._stats_model.columnCount()

    def setRowCount(self, rows: int) -> None:  # noqa: N802
        self._stats_model.resize(rows=rows)

    def setColumnCount(self, cols: int) -> None:  # noqa: N802
        self._stats_model.resize(cols=cols)

    def setHorizontalHeaderLabels(self, labels) -> None:  # noqa: N802
        self._stats_model.set_headers(list(labels))

    def setItem(self, row: int, col: int, item: Any) -> None:  # noqa: N802
        """Store the text and the foreground color of `item`, then drop the item.

        `item` is a QTableWidgetItem or anything with `.text()`. The code may set the
        color before it calls setItem, so keep it. Other item properties are not kept.
        """
        brush = None
        foreground = getattr(item, "foreground", None)
        if foreground is not None:
            candidate = foreground()
            if candidate.style() != Qt.NoBrush:
                brush = QBrush(candidate)
        self._stats_model.set_cell(row, col, item.text(), brush)

    def item(self, row: int, col: int) -> _CellRef | None:
        if not self._stats_model.has_cell(row, col):
            return None
        return _CellRef(self._stats_model, row, col)
