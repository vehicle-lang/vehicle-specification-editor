from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QProgressBar, QWidget

from vehicle_gui.components.StopButton import StopButton
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.result.ResultCard import CentredMessage, ResultCard
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.wording import format_seconds


class RunningCard(ResultCard):
    """A property being verified, or waiting to be: how long it has taken so far, and a way to stop."""

    stop_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self._message = CentredMessage()
        self._message.show_badge(Status.VERIFYING)
        self._progress = QProgressBar()
        self._progress.setObjectName("RunningProgress")
        self._progress.setTextVisible(False)
        self._progress.setFixedSize(280, 6)
        self._message.extra.addWidget(self._progress, alignment=self._message.heading.alignment())
        self._note = self._message.text
        stop = StopButton("Stop verifying")
        stop.clicked.connect(self.stop_requested)
        self._message.buttons.addWidget(stop)
        self._message.finish_buttons()
        self.body.addWidget(self._message)

    def show_result(self, name: str, result: PropertyResult) -> None:
        if result.status is Status.QUEUED:
            self._message.show_badge(Status.QUEUED)
            self._message.heading.setText(f"Waiting to verify {name}")
            self._note.setText("It will be verified once the properties before it are done.")
            self._progress.hide()
            return
        self._message.show_badge(Status.VERIFYING)
        self._message.heading.setText(f"Verifying {name} · {format_seconds(result.elapsed())} elapsed")
        self._note.setText(
            f"If {result.solver} finds a counter-example it appears here straight away, and verification stops."
        )
        self._show_progress(result)
        self._progress.show()

    def _show_progress(self, result: PropertyResult) -> None:
        """How many of its queries are done; moving back and forth until their number is known."""
        total = result.total_queries
        if not total:
            self._progress.setRange(0, 0)
            self._progress.setToolTip("")
            return
        done = result.queries_done()
        self._progress.setRange(0, total)
        self._progress.setValue(done)
        self._progress.setToolTip(f"{done} of {total} queries done")
