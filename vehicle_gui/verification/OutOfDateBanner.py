from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap


class OutOfDateBanner(QFrame):
    """Says that the specification has changed since its results were found, and offers to re-verify."""

    reverify_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("OutOfDateBanner")
        warning = QLabel()
        warning.setPixmap(pixmap("warning", 18, Colors.WARNING_TEXT, 2.0))
        self._text = QLabel()
        self._text.setObjectName("OutOfDateText")
        button = QPushButton("Re-verify all")
        button.setProperty("variant", "secondary")
        button.clicked.connect(self.reverify_requested)
        self._button = button

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)
        layout.addWidget(warning)
        layout.addWidget(self._text, 1)
        layout.addWidget(button)

    def set_can_verify(self, can_verify: bool) -> None:
        self._button.setEnabled(can_verify)

    def show_specification(self, file_name: str) -> None:
        self._text.setText(
            f"<b>{file_name} has changed since these results.</b> "
            f'<span style="color:{Colors.WARNING_TEXT_SECONDARY}">They may be out of date.</span>'
        )

