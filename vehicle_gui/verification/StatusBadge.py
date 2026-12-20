from typing import Optional

from PyQt6.QtCore import QRectF, QTimer
from PyQt6.QtGui import QHideEvent, QPaintEvent, QPainter, QShowEvent
from PyQt6.QtWidgets import QWidget

from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import SPIN_FRAME_MS, paint_status_icon


class StatusBadge(QWidget):
    """A status's round icon at a fixed size, whose verifying ring turns while it is shown."""

    def __init__(self, size: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._status: Optional[Status] = None
        self._ticker = QTimer(self)
        self._ticker.setInterval(SPIN_FRAME_MS)
        self._ticker.timeout.connect(self.update)

    def set_status(self, status: Status) -> None:
        self._status = status
        self._sync_ticker()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._status is None:
            return
        painter = QPainter(self)
        paint_status_icon(painter, QRectF(self.rect()).adjusted(1, 1, -1, -1), self._status)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_ticker()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self._sync_ticker()

    def _sync_ticker(self) -> None:
        """Ticks only while there is a turning ring to be seen."""
        if self._status is Status.VERIFYING and self.isVisible():
            if not self._ticker.isActive():
                self._ticker.start()
        else:
            self._ticker.stop()
