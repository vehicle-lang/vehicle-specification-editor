from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QStackedWidget, QWidget
from vehicle_lang.error import VehicleUserError

from vehicle_gui.components.SideSplitter import SideSplitter
from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.specification.EditorPane import EditorPane
from vehicle_gui.specification.ErrorsPanel import ErrorsPanel
from vehicle_gui.specification.LineMarker import LineMarker
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.ResourcesPanel import ResourcesPanel
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecResources import SpecResources


class SpecificationView(QWidget):
    """
    The Spec page: the editor on the left and, on the right, what the
    specification needs before it can be verified or, while its text has
    errors, the errors.
    """

    cursor_moved = pyqtSignal(int, int)  # line, column; both from 1

    # The right column starts at this share of the page, or this width if that is wider.
    SIDE_PANEL_SHARE = 0.38
    SIDE_PANEL_WIDTH = 330

    def __init__(
        self,
        model: SpecificationModel,
        resources: SpecResources,
        resolved: ResolvedSummary,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.editor = CodeEditor()
        self._editor_pane = EditorPane(self.editor)
        self._resources_panel = ResourcesPanel(model, resources, resolved, self.editor.document())
        self._errors_panel = ErrorsPanel()

        self._side_panel = QStackedWidget()
        self._side_panel.addWidget(self._resources_panel)
        self._side_panel.addWidget(self._errors_panel)

        splitter = SideSplitter(
            self._editor_pane, self._side_panel, self.SIDE_PANEL_WIDTH,
            side_minimum=260, main_minimum=360, handle_width=12, side_share=self.SIDE_PANEL_SHARE,
        )
        splitter.setObjectName("SpecSplitter")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.addWidget(splitter)

        self.editor.cursorPositionChanged.connect(self._on_cursor_position_changed)
        self._errors_panel.error_chosen.connect(self.editor.show_error)
        model.signals.summary_changed.connect(self._editor_pane.show_summary)
        model.signals.errors_changed.connect(self._show_errors)

    def show_markers(self, markers: list[LineMarker]) -> None:
        """Marks lines in the editor's margin, e.g. properties' results, with a key to them in its header."""
        self.editor.set_markers(markers)
        self._editor_pane.show_legend(markers)

    def _show_errors(self, errors: list[VehicleUserError]) -> None:
        self.editor.show_errors(errors)
        if errors:
            self._errors_panel.show_errors(errors)
            self._side_panel.setCurrentWidget(self._errors_panel)
        else:
            self._side_panel.setCurrentWidget(self._resources_panel)

    def _on_cursor_position_changed(self) -> None:
        cursor = self.editor.textCursor()
        self.cursor_moved.emit(cursor.blockNumber() + 1, cursor.positionInBlock() + 1)
