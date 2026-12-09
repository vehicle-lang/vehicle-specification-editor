from dataclasses import dataclass
from enum import Enum
from typing import Hashable

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen


class MarkerShape(Enum):
    CIRCLE = "circle"
    SQUARE = "square"  # Told apart from a circle without relying on colour.
    RING = "ring"


@dataclass(frozen=True)
class LineMarker:
    """A mark in the editor's margin beside a line, e.g. a property's last result."""

    key: Hashable  # What it marks, given back when it is clicked.
    line: int  # Counted from 1, in the text as it was when the marker was made.
    shape: MarkerShape
    colour: str
    kind: str  # What it means, in the editor's key to its markers, e.g. "holds".
    tooltip: str


def paint_marker(painter: QPainter, rect: QRectF, shape: MarkerShape, colour: str) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if shape is MarkerShape.RING:
        painter.setPen(QPen(QColor(colour), 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect.adjusted(0.8, 0.8, -0.8, -0.8))
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colour))
        if shape is MarkerShape.SQUARE:
            painter.drawRoundedRect(rect, 2, 2)
        else:
            painter.drawEllipse(rect)
    painter.restore()
