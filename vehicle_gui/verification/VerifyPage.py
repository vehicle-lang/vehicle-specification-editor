from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.verification.PropertyList import PropertyList
from vehicle_gui.verification.PropertyPanel import PropertyPanel
from vehicle_gui.verification.VerificationResults import VerificationResults
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class VerifyPage(QStackedWidget):
    """
    The Verify page: the properties and their results on the left, and the
    chosen one on the right. It shows results and asks for runs; it doesn't
    run anything itself.
    """

    verify_requested = pyqtSignal(object)  # The names of the properties to verify, or None for all.
    longer_limit_requested = pyqtSignal(object)  # Ditto, after choosing a longer time limit.
    stop_requested = pyqtSignal()
    line_requested = pyqtSignal(int)  # Show this line, counted from 1, in the editor.

    def __init__(self, results: VerificationResults, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("VerifyPage")
        self._results = results
        self._empty = _EmptyState()
        self.list = PropertyList(results)
        self.run_buttons = self.list.run_buttons
        self.panel = PropertyPanel(results, rendering)

        content = QWidget()
        layout = QHBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addWidget(self.list)
        layout.addWidget(self.panel, 1)
        self._content = content
        self.addWidget(self._empty)
        self.addWidget(content)

        self.list.address_chosen.connect(self.panel.show_address)
        self.panel.address_chosen.connect(self.list.choose)
        self.panel.verify_requested.connect(lambda name: self.verify_requested.emit([name]))
        self.panel.reverify_all_requested.connect(lambda: self.verify_requested.emit(None))
        self.panel.longer_limit_requested.connect(lambda name: self.longer_limit_requested.emit([name]))
        self.panel.stop_requested.connect(self.stop_requested)
        self.panel.line_requested.connect(self.line_requested)
        results.structure_changed.connect(self._show_content_or_empty)
        self._show_content_or_empty()

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        self.panel.show_specification(path, summary)

    def set_cache(self, cache: Optional[Path]) -> None:
        self.panel.set_cache(cache)

    def set_running(self, running: bool) -> None:
        self.panel.set_can_verify(not running)

    def _show_content_or_empty(self) -> None:
        self.setCurrentWidget(self._content if self._results.properties else self._empty)


class _EmptyState(QWidget):
    def __init__(self):
        super().__init__()
        title = QLabel("No properties to verify")
        title.setObjectName("EmptyStateTitle")
        text = QLabel("The specification's properties appear here once it is saved and type-checks.")
        text.setObjectName("EmptyStateText")

        layout = QVBoxLayout(self)
        layout.addStretch()
        for label in (title, text):
            layout.addWidget(label, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()
