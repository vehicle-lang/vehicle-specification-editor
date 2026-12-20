from typing import Optional

from PyQt6.QtCore import QItemSelectionModel, QModelIndex, QTimer, pyqtSignal
from PyQt6.QtWidgets import QAbstractItemView, QFrame, QHBoxLayout, QLabel, QTreeView, QVBoxLayout, QWidget
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.verification.FilterTiles import FilterTiles
from vehicle_gui.verification.PropertyFilter import Filter, PropertyFilter
from vehicle_gui.verification.PropertyListModel import ADDRESS_ROLE, PropertyListModel
from vehicle_gui.verification.PropertyRowDelegate import PropertyRowDelegate
from vehicle_gui.verification.RunButtons import RunButtons
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import SPIN_FRAME_MS
from vehicle_gui.verification.ProgressSummary import ProgressSummary
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address

class PropertyList(QFrame):
    """
    The left of the Verify page: Verify all and Search all, how far the
    properties have been checked, filters that also count how many hold and
    fail, and the properties, with groups' sub-properties beneath them.
    Choosing one shows it on the right.
    """

    address_chosen = pyqtSignal(object)  # PropertyAddress

    WIDTH = 280
    MARGIN = 16  # Around the top's contents; the rows line up with them.

    def __init__(self, results: VerificationResults, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("PropertyList")
        self.setFixedWidth(self.WIDTH)
        self._results = results

        self.run_buttons = RunButtons()
        self._count = QLabel()
        self._count.setObjectName("PropertyCount")
        self._progress = ProgressSummary()
        self._filters = FilterTiles()
        self._filters.chosen.connect(lambda filter_: self._filter.set_filter(filter_))

        self._model = PropertyListModel(results, self)
        self._filter = PropertyFilter(self)
        self._filter.setSourceModel(self._model)
        self._tree = QTreeView()
        self._tree.setObjectName("PropertyTree")
        self._tree.setModel(self._filter)
        self._tree.setItemDelegate(PropertyRowDelegate(self._tree))
        self._tree.setHeaderHidden(True)
        self._tree.setRootIsDecorated(False)
        self._tree.setIndentation(30)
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

        # Redraws times, and turns the verifying rings, while properties are being verified.
        self._ticker = QTimer(self)
        self._ticker.setInterval(SPIN_FRAME_MS)
        self._ticker.timeout.connect(self._tree.viewport().update)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_top())
        rows = QVBoxLayout()
        rows.setContentsMargins(self.MARGIN - PropertyRowDelegate.INSET, 8, self.MARGIN - PropertyRowDelegate.INSET, 8)
        rows.addWidget(self._tree)
        layout.addLayout(rows, 1)

        results.changed.connect(self._on_results_changed)
        self._on_results_changed()

    def _build_top(self) -> QWidget:
        top = QFrame()
        top.setObjectName("PropertyListTop")
        title = QLabel("Properties", top)
        title.setObjectName("PropertyListTitle")
        heading = QHBoxLayout()
        heading.setSpacing(8)
        heading.addWidget(title)
        heading.addWidget(self._count)
        heading.addStretch(1)

        layout = QVBoxLayout(top)
        layout.setContentsMargins(self.MARGIN, self.MARGIN, self.MARGIN, self.MARGIN)
        layout.setSpacing(0)
        layout.addLayout(heading)
        layout.addSpacing(12)
        layout.addWidget(self.run_buttons)
        layout.addSpacing(18)
        layout.addWidget(self._progress)
        layout.addSpacing(14)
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
        self._count.setText(f"{len(self._results.properties):,}")
        self._progress.show_counts(counts)
        for filter_ in Filter:
            self._filters.set_count(filter_, sum(number for status, number in counts.items() if filter_.accepts(status)))
        if self._results.running:
            if not self._ticker.isActive():  # Restarting it on every change could keep it from ever firing.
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

