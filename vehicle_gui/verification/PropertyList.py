from collections import Counter
from typing import Optional

from PyQt6.QtCore import QItemSelectionModel, QModelIndex, QTimer, pyqtSignal
from PyQt6.QtWidgets import QAbstractItemView, QFrame, QHBoxLayout, QLabel, QTreeView, QVBoxLayout, QWidget
from vehicle_lang.verify import PropertyAddress

from vehicle_gui.components.SegmentedControl import SegmentedControl
from vehicle_gui.verification.PropertyFilter import Filter, PropertyFilter
from vehicle_gui.verification.PropertyListModel import ADDRESS_ROLE, PropertyListModel
from vehicle_gui.verification.PropertyRowDelegate import PropertyRowDelegate
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.SummaryBar import SummaryBar
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address

_FILTERS = list(Filter)


class PropertyList(QFrame):
    """
    The left of the Verify page: how many properties hold and fail, filters,
    and the properties, with groups' sub-properties beneath them. Choosing
    one shows it on the right.
    """

    address_chosen = pyqtSignal(object)  # PropertyAddress

    WIDTH = 264

    def __init__(self, results: VerificationResults, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("PropertyList")
        self.setFixedWidth(self.WIDTH)
        self._results = results

        self._summary = QLabel()
        self._summary.setObjectName("PropertyListSummary")
        self._bar = SummaryBar()
        self._filters = SegmentedControl([filter_.value for filter_ in _FILTERS])
        self._filters.chosen.connect(lambda position: self._filter.set_filter(_FILTERS[position]))

        self._model = PropertyListModel(results, self)
        self._filter = PropertyFilter(self)
        self._filter.setSourceModel(self._model)
        self._tree = QTreeView()
        self._tree.setObjectName("PropertyTree")
        self._tree.setModel(self._filter)
        self._tree.setItemDelegate(PropertyRowDelegate(self._tree))
        self._tree.setHeaderHidden(True)
        self._tree.setRootIsDecorated(False)
        self._tree.setIndentation(22)
        self._tree.setUniformRowHeights(True)
        self._tree.setMouseTracking(True)
        self._tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._tree.setExpandsOnDoubleClick(True)
        self._tree.selectionModel().currentChanged.connect(self._on_current_changed)

        self._chosen: Optional[PropertyAddress] = None
        self._expanded: set[str] = set()  # The groups that are open, by name.
        self._tree.expanded.connect(lambda index: self._expanded.add(index.data(ADDRESS_ROLE).propertyName))
        self._tree.collapsed.connect(lambda index: self._expanded.discard(index.data(ADDRESS_ROLE).propertyName))
        self._model.modelReset.connect(self._restore_view)

        # Redraws times while properties are being verified.
        self._ticker = QTimer(self)
        self._ticker.setInterval(1000)
        self._ticker.timeout.connect(self._tree.viewport().update)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_top())
        layout.addWidget(self._tree, 1)

        results.changed.connect(self._on_results_changed)
        self._on_results_changed()

    def _build_top(self) -> QWidget:
        title = QLabel("Properties")
        title.setObjectName("PropertyListTitle")
        heading = QHBoxLayout()
        heading.addWidget(title)
        heading.addStretch()
        heading.addWidget(self._summary)

        top = QFrame()
        top.setObjectName("PropertyListTop")
        layout = QVBoxLayout(top)
        layout.setContentsMargins(12, 12, 12, 10)
        layout.setSpacing(10)
        layout.addLayout(heading)
        layout.addWidget(self._bar)
        layout.addWidget(self._filters)
        return top

    # Choosing

    @property
    def chosen(self) -> Optional[PropertyAddress]:
        return self._chosen

    def choose(self, address: PropertyAddress) -> None:
        source = self._model.index_of(address)
        if address.propertyIndices:
            self._tree.expand(self._filter.mapFromSource(source.parent()))
        index = self._filter.mapFromSource(source)
        if index.isValid():
            self._tree.selectionModel().setCurrentIndex(index, QItemSelectionModel.SelectionFlag.ClearAndSelect)
            self._tree.scrollTo(index)
        self._set_chosen(address)

    def choose_default(self) -> None:
        """The first property that fails, or else the first property."""
        if not self._results.properties:
            return
        failing = next(
            (scalar_address(summary.name) for summary in self._results.properties
             if self._results.status(scalar_address(summary.name)) is Status.FAILS),
            None,
        )
        self.choose(failing or scalar_address(self._results.properties[0].name))

    def _on_current_changed(self, current: QModelIndex, _previous: QModelIndex) -> None:
        address = current.data(ADDRESS_ROLE)
        if address is not None:
            self._set_chosen(address)

    def _set_chosen(self, address: PropertyAddress) -> None:
        if address != self._chosen:
            self._chosen = address
            self.address_chosen.emit(address)

    # Updating

    def _on_results_changed(self) -> None:
        counts = self._results.counts()
        self._summary.setText(_summary_text(counts))
        self._bar.show_counts(counts)
        self._filters.set_label(1, f"Fails {counts[Status.FAILS]}")
        self._filters.set_label(2, f"Holds {counts[Status.HOLDS]}")
        if self._results.running:
            self._ticker.start()
        else:
            self._ticker.stop()

    def _restore_view(self) -> None:
        """After the properties change, opens the groups that were open, and chooses what was chosen."""
        for name in set(self._expanded):
            self._tree.expand(self._filter.mapFromSource(self._model.index_of(scalar_address(name))))
        chosen = self._chosen
        if chosen is not None and self._model.index_of(chosen).isValid():
            self._chosen = None
            self.choose(chosen)
        elif self._results.properties:
            self._chosen = None
            self.choose_default()


def _summary_text(counts: Counter[Status]) -> str:
    total = sum(counts.values())
    if total == 0:
        return ""
    if counts[Status.NOT_CHECKED] == total:
        return f"{total} not checked"
    other = total - counts[Status.HOLDS] - counts[Status.FAILS]
    text = f"{counts[Status.HOLDS]} hold · {counts[Status.FAILS]} fail"
    return text + (f" · {other} other" if other else "")
