from typing import Optional, Protocol

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QScrollArea, QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.specification import resource_help
from vehicle_gui.specification.ReadinessCard import ReadinessCard, readiness_checks
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.ResourceCards import FilesCard, ParametersCard, RenderersCard
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.theme.stylesheet import discard_widget


class _Refreshable(Protocol):
    def refresh(self) -> None: ...


class ResourcesPanel(QScrollArea):
    """
    The right of the Spec page when the specification type-checks: whether
    it is ready to verify, then a card for each kind of declaration that
    needs something from the user. Cards with nothing to show are left out.
    """

    def __init__(
        self,
        model: SpecificationModel,
        resources: SpecResources,
        resolved: ResolvedSummary,
        document: QTextDocument,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._model = model
        self._resources = resources
        self._resolved = resolved
        self._document = document

        content = QWidget()
        content.setObjectName("SidePanelContent")
        self._column = QVBoxLayout(content)
        self._column.setContentsMargins(0, 0, 0, 0)
        self._column.setSpacing(12)
        self._readiness = ReadinessCard()
        self._column.addWidget(self._readiness)
        self._column.addStretch()
        self.setWidget(content)

        self._built_for: Optional[SpecificationSummary] = None
        self._cards: list[_Refreshable] = []
        resources.changed.connect(self._update)
        resolved.changed.connect(self._update)
        document.modificationChanged.connect(lambda _modified: self._update())

    def _update(self) -> None:
        summary = self._resources.summary
        if summary is not self._built_for:
            self._build_cards(summary)
        for card in self._cards:
            card.refresh()
        saved = self._model.get_specification_path() is not None and not self._document.isModified()
        self._readiness.show_checks(readiness_checks(self._resources, self._resolved, saved))

    def _build_cards(self, summary: Optional[SpecificationSummary]) -> None:
        for card in self._cards:
            self._column.removeWidget(card)
            discard_widget(card)
        self._cards = []
        self._built_for = summary
        if summary is None:
            return
        resources = self._resources
        cards = []
        if summary.networks:
            cards.append(FilesCard(
                "Networks", resource_help.NETWORKS, summary.networks, "ONNX networks (*.onnx);;All Files (*)",
                resources.network, resources.set_network, lambda: resources.folder, self._resolved.problems,
            ))
        if summary.datasets:
            cards.append(FilesCard(
                "Datasets", resource_help.DATASETS, summary.datasets, "All Files (*)",
                resources.dataset, resources.set_dataset, lambda: resources.folder, self._resolved.problems,
            ))
        if summary.parameters:
            cards.append(ParametersCard(resources, summary.parameters, self._resolved.problems))
        if summary.types:
            cards.append(RenderersCard(resources, summary.types))
        for index, card in enumerate(cards):
            self._column.insertWidget(index + 1, card)
        self._cards = cards
