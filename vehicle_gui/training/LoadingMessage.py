import time

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QProgressBar, QWidget

from vehicle_gui.verification.result.ResultCard import CentredMessage
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.wording import format_seconds


class LoadingMessage(CentredMessage):
    """That the loss function is being generated, and for how long so far, as the Verify page shows a run."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.show_badge(Status.VERIFYING)
        self.text.setText("Vehicle is compiling the specification's properties into a loss function.")
        progress = QProgressBar()
        progress.setObjectName("RunningProgress")  # The Verify page's.
        progress.setTextVisible(False)
        progress.setFixedSize(280, 6)
        progress.setRange(0, 0)  # Moving back and forth, as how long it will take isn't known.
        self.extra.addWidget(progress, alignment=self.heading.alignment())
        self.finish_buttons()

        self._started = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._show_elapsed)

    def start(self) -> None:
        """Counts from now."""
        self._started = time.monotonic()
        self._show_elapsed()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def _show_elapsed(self) -> None:
        elapsed = format_seconds(time.monotonic() - self._started)
        self.heading.setText(f"Generating the loss function · {elapsed} elapsed")
