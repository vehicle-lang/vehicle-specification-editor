from typing import Any, Optional

from PyQt6.QtCore import QAbstractItemModel, QModelIndex, QObject, Qt
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.verification.InputChange import joined
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import format_duration
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name, scalar_address

# Data roles, besides the display name.
ADDRESS_ROLE = Qt.ItemDataRole.UserRole + 1
STATUS_ROLE = Qt.ItemDataRole.UserRole + 2
DETAIL_ROLE = Qt.ItemDataRole.UserRole + 3  # The time taken, or a group's counts.
IS_GROUP_ROLE = Qt.ItemDataRole.UserRole + 4
STALE_ROLE = Qt.ItemDataRole.UserRole + 5  # Whether the result may be out of date.

# A top-level row's internal id; a sub-property's is its group's row plus one.
_TOP_LEVEL = 0


class PropertyListModel(QAbstractItemModel):
    """The properties and their results as a tree: groups have their sub-properties as children."""

    def __init__(self, results: VerificationResults, parent: QObject | None = None):
        super().__init__(parent)
        self._results = results
        results.structure_changed.connect(self._reset)
        results.changed.connect(self._refresh)

    # Structure

    def index(self, row: int, column: int, parent: QModelIndex = QModelIndex()) -> QModelIndex:
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        if not parent.isValid():
            return self.createIndex(row, column, _TOP_LEVEL)
        return self.createIndex(row, column, parent.row() + 1)

    def parent(self, child: QModelIndex = QModelIndex()) -> QModelIndex:  # type: ignore[override]
        if not child.isValid() or child.internalId() == _TOP_LEVEL:
            return QModelIndex()
        return self.createIndex(child.internalId() - 1, 0, _TOP_LEVEL)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if not parent.isValid():
            return len(self._results.properties)
        if parent.internalId() != _TOP_LEVEL:
            return 0
        return len(self._results.sub_properties(self._name(parent.row())))

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 1

    def address(self, index: QModelIndex) -> Optional[PropertyAddress]:
        if not index.isValid():
            return None
        if index.internalId() == _TOP_LEVEL:
            return scalar_address(self._name(index.row()))
        return self._results.sub_properties(self._name(index.internalId() - 1))[index.row()]

    def index_of(self, address: PropertyAddress) -> QModelIndex:
        names = [summary.name for summary in self._results.properties]
        if address.propertyName not in names:
            return QModelIndex()
        top = self.index(names.index(address.propertyName), 0)
        if not address.propertyIndices:
            return top
        sub_properties = self._results.sub_properties(address.propertyName)
        if address not in sub_properties:
            return QModelIndex()
        return self.index(sub_properties.index(address), 0, top)

    def _name(self, row: int) -> str:
        return self._results.properties[row].name

    # Data

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        address = self.address(index)
        if address is None:
            return None
        is_group = self._results.is_group_address(address)
        if role == Qt.ItemDataRole.DisplayRole:
            return display_name(address)
        if role == ADDRESS_ROLE:
            return address
        if role == STATUS_ROLE:
            return self._results.status(address)
        if role == IS_GROUP_ROLE:
            return is_group
        if role == DETAIL_ROLE:
            return self._group_detail(address.propertyName) if is_group else self._time(address)
        if role == STALE_ROLE:
            return bool(self._results.changes_at(address))
        if role == Qt.ItemDataRole.ToolTipRole:
            return self._stale_tooltip(address)
        return None

    def _stale_tooltip(self, address: PropertyAddress) -> Optional[str]:
        changes = self._results.changes_at(address)
        if not changes:
            return None
        verb = "has" if len(changes) == 1 else "have"
        return f"May be out of date: {joined(changes)} {verb} changed since it was verified."

    def _time(self, address: PropertyAddress) -> str:
        result = self._results.result(address)
        if result.status in (Status.NOT_CHECKED, Status.QUEUED):
            return ""
        return format_duration(result.elapsed())

    def _group_detail(self, name: str) -> str:
        counts = self._results.group_counts(name)
        total = sum(counts.values())
        if total == 0:
            return ""
        if counts[Status.FAILS]:
            return f"{counts[Status.FAILS]} of {total} fail"
        if counts[Status.HOLDS] == total:
            return f"all {total} hold"
        return str(total)

    # Updates

    def _reset(self) -> None:
        self.beginResetModel()
        self.endResetModel()

    def _refresh(self) -> None:
        rows = self.rowCount()
        if rows == 0:
            return
        self.dataChanged.emit(self.index(0, 0), self.index(rows - 1, 0))
        for row in range(rows):
            parent = self.index(row, 0)
            children = self.rowCount(parent)
            if children:
                self.dataChanged.emit(self.index(0, 0, parent), self.index(children - 1, 0, parent))
