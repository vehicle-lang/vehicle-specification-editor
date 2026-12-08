from importlib.metadata import PackageNotFoundError, version

from PyQt6.QtWidgets import QLabel, QStatusBar, QWidget
from vehicle_lang import VERSION as VEHICLE_VERSION


class StatusBar(QStatusBar):
    """The thin bar along the bottom: where the cursor is, and the versions in use."""

    HEIGHT = 24

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizeGripEnabled(False)
        self.setFixedHeight(self.HEIGHT)

        self._location = QLabel()
        self.addWidget(self._location)
        self.addPermanentWidget(QLabel(f"Vehicle {VEHICLE_VERSION}"))
        self.addPermanentWidget(QLabel(f"Editor {_editor_version()}"))

    def show_cursor(self, line: int, column: int) -> None:
        self._location.setText(f"Ln {line}, Col {column}")

    def show_no_specification(self) -> None:
        self._location.setText("No specification open")


def _editor_version() -> str:
    try:
        return version("vehicle_gui")
    except PackageNotFoundError:
        return "unknown"
