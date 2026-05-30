from typing import List

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QListWidget, QVBoxLayout, QWidget
from vehicle_lang import VehicleUserError

from vehicle_gui.components.HeaderLabel import HeaderLabel


class ErrorsWidget(QWidget):
    """Reusable panel for displaying type-check and validation errors."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        title = HeaderLabel("Errors")

        self._errors_list = QListWidget()
        self._errors_list.setWordWrap(True)
        self._errors_list.setAlternatingRowColors(True)
        self._errors_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self._errors_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._errors_list.setStyleSheet(
            "QListWidget {"
            "  border: 1px solid #d9a3a3;"
            "  border-radius: 6px;"
            "  background: #fff7f7;"
            "}"
            "QListWidget::item {"
            "  border-bottom: 1px solid #efd3d3;"
            "  padding: 8px;"
            "}"
        )

        layout.addWidget(title)
        layout.addWidget(self._errors_list)

    def set_errors(self, errors: List[VehicleUserError]):
        """Set the list of errors to display."""
        self.clear_errors()
        for error in errors:
            self._errors_list.addItem(str(error))

    def clear_errors(self):
        """Clear all displayed errors."""
        self._errors_list.clear()