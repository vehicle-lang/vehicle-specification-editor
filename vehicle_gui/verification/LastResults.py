from collections import Counter

from PyQt6.QtCore import QRectF, QSize
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import STATUS_COLOURS
from vehicle_gui.verification.SummaryBar import SummaryBar
from vehicle_gui.verification.wording import results_summary

# Up to this many properties, a dot each; more, and a bar.
_MAX_DOTS = 12
_ORDER = (Status.HOLDS, Status.FAILS, Status.UNDECIDED, Status.NOT_CHECKED)


class LastResults(QWidget):
    """A specification's last results in a line, e.g. for a recent one: a dot per property, and "3 hold · 5 fail"."""

    def __init__(self, counts: Counter[Status], with_dots: bool = True, parent: QWidget | None = None):
        super().__init__(parent)
        text = QLabel(results_summary(counts))
        text.setObjectName("LastResultsText")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        total = sum(counts.values())
        if with_dots and 0 < total <= _MAX_DOTS:
            layout.addWidget(_Dots(counts))
        elif with_dots and total:
            bar = SummaryBar()
            bar.setFixedWidth(80)
            bar.show_counts(counts)
            layout.addWidget(bar)
        layout.addWidget(text)
        # Its own width: the name and folder beside it are cut short instead.
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)


class _Dots(QWidget):
    SIZE, GAP = 8, 4

    def __init__(self, counts: Counter[Status]):
        super().__init__()
        self._statuses = [status for status in _ORDER for _ in range(counts[status])]
        self.setFixedSize(self.sizeHint())

    def sizeHint(self) -> QSize:
        count = len(self._statuses)
        return QSize(count * self.SIZE + max(count - 1, 0) * self.GAP, self.SIZE + 2)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for position, status in enumerate(self._statuses):
            rect = QRectF(position * (self.SIZE + self.GAP), 1, self.SIZE, self.SIZE)
            colour = QColor(STATUS_COLOURS[status].accent)
            if status is Status.NOT_CHECKED:
                painter.setPen(QPen(colour, 1.5))
                painter.setBrush(QColor(0, 0, 0, 0))
                painter.drawEllipse(rect.adjusted(0.75, 0.75, -0.75, -0.75))
            else:
                painter.setPen(QPen(QColor(0, 0, 0, 0)))
                painter.setBrush(colour)
                painter.drawEllipse(rect)
