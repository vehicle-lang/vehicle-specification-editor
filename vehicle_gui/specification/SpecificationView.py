from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QSplitter, QStackedWidget, QWidget

from vehicle_lang.list import SpecificationSummary

from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.specification.ErrorsWidget import ErrorsWidget
from vehicle_gui.specification.ResourceInputsView import ResourceInputsView
from vehicle_gui.specification.SpecificationModel import SpecificationModel, TypingResult


class SpecificationView(QSplitter):
    """
    The Spec page: the editor on the left and, on the right, the resources
    the specification needs or, if it doesn't type-check, its errors.
    """

    cursor_moved = pyqtSignal(int, int)  # line, column; both from 1

    def __init__(self, model: SpecificationModel, parent: QWidget | None = None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setChildrenCollapsible(False)

        self.editor = CodeEditor(lang="external", theme="vse-style")
        self.resources_panel = ResourceInputsView(self)
        self._errors_panel = ErrorsWidget(self)

        self._right_panel = QStackedWidget()
        self._right_panel.addWidget(self.resources_panel)
        self._right_panel.addWidget(self._errors_panel)

        self.addWidget(self.editor)
        self.addWidget(self._right_panel)
        self.setStretchFactor(0, 3)
        self.setStretchFactor(1, 2)

        self.editor.cursorPositionChanged.connect(self._on_cursor_position_changed)
        model.signals.specification_typing_result_changed.connect(self._show_typing_result)

    def _show_typing_result(self, typing_result: TypingResult) -> None:
        self.editor.clear_errors()
        self._errors_panel.clear_errors()
        self.resources_panel.clear_input_boxes()

        match typing_result:
            case None:
                self._right_panel.setCurrentWidget(self.resources_panel)
            case SpecificationSummary():
                self.resources_panel.load_specification_summary(typing_result)
                self._right_panel.setCurrentWidget(self.resources_panel)
            case errors:
                self.editor.add_errors(errors)
                self._errors_panel.set_errors(errors)
                self._right_panel.setCurrentWidget(self._errors_panel)

    def _on_cursor_position_changed(self) -> None:
        cursor = self.editor.textCursor()
        self.cursor_moved.emit(cursor.blockNumber() + 1, cursor.positionInBlock() + 1)
