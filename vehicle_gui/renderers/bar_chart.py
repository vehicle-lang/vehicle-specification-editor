"""A bar per value, for the renderers of a network's scores."""

from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPaintEvent
from PyQt6.QtWidgets import QSizePolicy, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import mono_font

# A vector longer than this is too long to read as bars.
MAX_BARS = 100


def vector_problem(shape: Optional[tuple[int, ...]]) -> Optional[str]:
    """Why values of the shape can't be drawn as bars, or None if they can."""
    if shape is None or len(shape) != 1 or not 2 <= shape[0] <= MAX_BARS:
        return f"Can only draw a vector of 2 to {MAX_BARS} numbers, e.g. Tensor Real [10]"
    return None


@dataclass(frozen=True)
class Bar:
    label: str
    value: float
    text: str  # The value as written beside the bar.
    highlighted: bool = False


class BarChart(QWidget):
    """
    Horizontal bars, one per value, from zero, on a scale from `low` to
    `high`, with each value written at the end of its row, and a note under them.
    """

    ROW = 22
    BAR = 12
    GAP = 10
    MAX_WIDTH = 560

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._bars: list[Bar] = []
        self._low, self._high = 0.0, 1.0
        self._note = ""
        self._font = mono_font(13)
        self._note_font = QFont()
        self._note_font.setPixelSize(13)

    def show_bars(self, bars: list[Bar], low: float, high: float, note: str = "") -> None:
        self._bars, self._low, self._high, self._note = bars, min(low, 0.0), max(high, 0.0), note
        self.setFixedHeight(self.sizeHint().height())
        self.update()

    def sizeHint(self) -> QSize:
        note = self.ROW + 4 if self._note else 0
        return QSize(self.MAX_WIDTH, len(self._bars) * self.ROW + note)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(self._font)
        metrics = painter.fontMetrics()
        label_width = max((metrics.horizontalAdvance(bar.label) for bar in self._bars), default=0)
        text_width = max((metrics.horizontalAdvance(bar.text) for bar in self._bars), default=0)
        width = min(self.width(), self.MAX_WIDTH)
        track = QRectF(label_width + self.GAP, 0, width - label_width - text_width - 2 * self.GAP, self.ROW)
        span = (self._high - self._low) or 1.0

        def x_of(value: float) -> float:
            return track.left() + (value - self._low) / span * track.width()

        zero = x_of(0.0)
        for row, bar in enumerate(self._bars):
            top = row * self.ROW
            painter.setPen(QColor(Colors.TEXT if bar.highlighted else Colors.TEXT_SECONDARY))
            painter.drawText(QRectF(0, top, label_width, self.ROW), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, bar.label)
            bar_top = top + (self.ROW - self.BAR) / 2
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(Colors.DIVIDER))
            painter.drawRoundedRect(QRectF(track.left(), bar_top, track.width(), self.BAR), 3, 3)
            end = x_of(bar.value)
            painter.setBrush(QColor(Colors.ACCENT if bar.highlighted else Colors.RUNNING))
            painter.drawRoundedRect(QRectF(min(zero, end), bar_top, abs(end - zero), self.BAR), 3, 3)
            painter.setPen(QColor(Colors.TEXT if bar.highlighted else Colors.TEXT_SECONDARY))
            painter.drawText(QRectF(track.right() + self.GAP, top, text_width, self.ROW), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, bar.text)
        if self._low < 0 < self._high:
            painter.setPen(QColor(Colors.EDGE))
            painter.drawLine(QRectF(zero, 0, 0, len(self._bars) * self.ROW).topLeft(), QRectF(zero, 0, 0, len(self._bars) * self.ROW).bottomLeft())
        if self._note:
            painter.setFont(self._note_font)
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            painter.drawText(QRectF(0, len(self._bars) * self.ROW + 4, width, self.ROW), Qt.AlignmentFlag.AlignVCenter, self._note)
        painter.end()
