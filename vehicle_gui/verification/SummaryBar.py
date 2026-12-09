from collections import Counter

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QPainter, QPainterPath
from PyQt6.QtWidgets import QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.Status import Status

# The statuses shown in the bar, in order, with their colours; the rest is left as the track.
_SEGMENTS = [
    (Status.HOLDS, Colors.HOLDS),
    (Status.FAILS, Colors.FAILS),
    (Status.UNDECIDED, Colors.UNDECIDED),
    (Status.VERIFYING, Colors.RUNNING),
]


class SummaryBar(QWidget):
    """A thin bar split in proportion to how many properties hold, fail, are undecided or are running."""

    HEIGHT = 6

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(self.HEIGHT)
        self._counts: Counter[Status] = Counter()

    def show_counts(self, counts: Counter[Status]) -> None:
        self._counts = counts
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect())
        clip = QPainterPath()
        clip.addRoundedRect(bounds, self.HEIGHT / 2, self.HEIGHT / 2)
        painter.setClipPath(clip)
        painter.fillRect(bounds, QColor(Colors.UNDECIDED_BACKGROUND))

        total = sum(self._counts.values())
        if total == 0:
            return
        x = bounds.left()
        for status, colour in _SEGMENTS:
            width = bounds.width() * self._counts[status] / total
            painter.fillRect(QRectF(x, bounds.top(), width, bounds.height()), QColor(colour))
            x += width
