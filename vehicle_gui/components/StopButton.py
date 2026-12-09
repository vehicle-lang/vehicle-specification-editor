from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QPushButton, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap


class StopButton(QPushButton):
    """Stops the running verification: red, with a stop square, so that it is easy to find while a run goes on."""

    def __init__(self, text: str = "Stop", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setProperty("variant", "danger")
        self.setIcon(QIcon(pixmap("stop", 16, Colors.ERROR_TEXT)))
        self.setIconSize(QSize(16, 16))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Stop verifying. Properties it hasn't finished are left not checked.")
