from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from vehicle_gui.components.instant_tooltip import hide_tooltip, show_tooltip_now
from vehicle_gui.theme.Colors import Colors


class HelpMark(QWidget):
    """A small circled question mark that explains what it is next to as soon as the pointer is over it."""

    SIZE = 16

    def __init__(self, explanation: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.explanation = explanation
        self.setFixedSize(QSize(self.SIZE, self.SIZE))
        self.setCursor(Qt.CursorShape.WhatsThisCursor)
        self._hovered = False

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        show_tooltip_now(self.explanation, event.globalPosition().toPoint(), self)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        hide_tooltip()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        colour = QColor(Colors.ACCENT if self._hovered else Colors.UNDECIDED)
        painter.setPen(QPen(colour, 1.3))
        painter.setBrush(QColor(Colors.ACCENT_SOFT) if self._hovered else Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect)
        font = QFont(self.font())
        font.setPixelSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "?")
