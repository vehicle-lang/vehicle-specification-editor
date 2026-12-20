from enum import Enum

from PyQt6.QtCore import QModelIndex, QObject, QSortFilterProxyModel

from vehicle_gui.verification.PropertyListModel import IS_GROUP_ROLE, STATUS_ROLE
from vehicle_gui.verification.Status import Status


class Filter(Enum):
    ALL = "Total"
    FAILS = "Fail"
    HOLDS = "Hold"
    OTHER = "Unknown"

    def accepts(self, status: Status) -> bool:
        match self:
            case Filter.ALL:
                return True
            case Filter.FAILS:
                return status is Status.FAILS
            case Filter.HOLDS:
                return status is Status.HOLDS
            case Filter.OTHER:
                return status not in (Status.FAILS, Status.HOLDS)


class PropertyFilter(QSortFilterProxyModel):
    """
    Shows only the properties with a status, e.g. those that fail. A group is
    shown, with just its matching sub-properties, if any of them match.
    """

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._filter = Filter.ALL
        self.setRecursiveFilteringEnabled(True)

    @property
    def filter(self) -> Filter:
        return self._filter

    def set_filter(self, filter_: Filter) -> None:
        self._filter = filter_
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        if self._filter is Filter.ALL:
            return True
        source = self.sourceModel()
        index = source.index(source_row, 0, source_parent)
        if index.data(IS_GROUP_ROLE) and source.rowCount(index) > 0:
            return False  # Shown if any of its sub-properties are.
        return self._filter.accepts(index.data(STATUS_ROLE))
