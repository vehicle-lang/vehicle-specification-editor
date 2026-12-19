from collections import Counter
from importlib.metadata import PackageNotFoundError, version

from PyQt6.QtWidgets import QLabel, QStatusBar, QWidget
from vehicle_lang import __version__ as VEHICLE_VERSION

from vehicle_gui.verification.Status import Status


class StatusBar(QStatusBar):
    """
    The thin bar along the bottom: where the cursor is and how many of the
    specification's properties have been checked, and the versions in use.
    """

    HEIGHT = 24

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizeGripEnabled(False)
        self.setFixedHeight(self.HEIGHT)

        self._location = QLabel()
        self.addWidget(self._location)
        self._results = QLabel()
        self._results.setObjectName("StatusBarResults")
        self.addWidget(self._results)
        self.addPermanentWidget(QLabel(f"Vehicle {VEHICLE_VERSION}"))
        self.addPermanentWidget(QLabel(f"Editor {_editor_version()}"))

    def show_cursor(self, line: int, column: int) -> None:
        self._location.setText(f"Ln {line}, Col {column}")

    def show_no_specification(self) -> None:
        self._location.setText("No specification open")
        self._results.setText("")

    def show_results(self, counts: Counter[Status]) -> None:
        """E.g. "8 of 10 properties checked", or "Verifying · 3 of 10 checked" during a run."""
        self._results.setText(results_progress(counts))


def results_progress(counts: Counter[Status]) -> str:
    total = sum(counts.values())
    if total == 0:
        return ""
    checked = sum(counts[status] for status in (Status.HOLDS, Status.FAILS, Status.UNDECIDED))
    if any(status.is_active for status in counts if counts[status]):
        return f"Verifying · {checked} of {total} checked"
    noun = "property" if total == 1 else "properties"
    return f"{checked} of {total} {noun} checked"


def _editor_version() -> str:
    try:
        return version("vehicle_gui")
    except PackageNotFoundError:
        return "unknown"
