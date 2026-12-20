"""How each status is drawn: its colours, and the round icon used in lists."""

import time
from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.Status import Status


@dataclass(frozen=True)
class StatusColours:
    accent: str  # Bars, squares and icons.
    text: str  # Text on `background`, e.g. in the status pill.
    background: str
    glyph: Optional[str] = None  # Drawn in the icon; None for an outlined circle.


STATUS_COLOURS = {
    Status.HOLDS: StatusColours(Colors.HOLDS, Colors.HOLDS_TEXT, Colors.HOLDS_BACKGROUND, "✓"),
    Status.FAILS: StatusColours(Colors.FAILS, Colors.FAILS_TEXT, Colors.FAILS_BACKGROUND, "✕"),
    Status.UNDECIDED: StatusColours(Colors.UNDECIDED, Colors.UNDECIDED_TEXT, Colors.UNDECIDED_BACKGROUND, "?"),
    Status.VERIFYING: StatusColours(Colors.RUNNING, Colors.ACCENT_TEXT, Colors.SELECTED_BACKGROUND),
    Status.QUEUED: StatusColours(Colors.NOT_CHECKED, Colors.TEXT_SECONDARY, Colors.UNDECIDED_BACKGROUND),
    Status.NOT_CHECKED: StatusColours(Colors.BORDER_STRONG, Colors.TEXT_SECONDARY, Colors.UNDECIDED_BACKGROUND),
}

_ICON_GLYPH_COLOURS = {
    Status.HOLDS: Colors.HOLDS,
    Status.FAILS: Colors.FAILS_ICON,
    Status.UNDECIDED: Colors.TEXT_TERTIARY,
}


STALE_OPACITY = 0.35
"""How opaque the icon of a result that may be out of date is, inside an outline of its colour."""

SPIN_PERIOD = 1.2
"""Seconds for the blue part of the verifying ring to go round once."""

SPIN_FRAME_MS = 33
"""How often, in milliseconds, to repaint a verifying icon so that it turns smoothly."""


def paint_status_icon(painter: QPainter, rect: QRectF, status: Status, stale: bool = False) -> None:
    """
    A small round icon: a tinted disc with a glyph for a decided or undecided
    property, a part-blue ring while verifying, a dashed ring while waiting,
    and a plain ring if not checked. A result that may be out of date is
    drawn faded, inside an outline of its colour, as the editor marks it.
    The blue part of the verifying ring is placed by the clock, so that every
    one on screen turns together: repaint it every `SPIN_FRAME_MS` to animate it.
    """
    if not stale or STATUS_COLOURS[status].glyph is None:
        _paint_icon(painter, rect, status)
        return
    painter.save()
    painter.setOpacity(painter.opacity() * STALE_OPACITY)
    _paint_icon(painter, rect, status)
    painter.restore()
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(STATUS_COLOURS[status].accent), 1.3))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(rect.adjusted(0.65, 0.65, -0.65, -0.65))
    painter.restore()


def _paint_icon(painter: QPainter, rect: QRectF, status: Status) -> None:
    colours = STATUS_COLOURS[status]
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if colours.glyph is not None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colours.background))
        painter.drawEllipse(rect)
        if status in (Status.HOLDS, Status.FAILS):
            _paint_mark(painter, rect, status)
            painter.restore()
            return
        font = QFont(painter.font())
        font.setPixelSize(max(8, int(rect.height() * 0.6)))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(_ICON_GLYPH_COLOURS[status]))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, colours.glyph)
    else:
        ring = rect.adjusted(1, 1, -1, -1)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if status is Status.VERIFYING:
            painter.setPen(QPen(QColor(Colors.RUNNING_TRACK), 2))
            painter.drawEllipse(ring)
            painter.setPen(QPen(QColor(Colors.ACCENT), 2))
            turn = time.monotonic() / SPIN_PERIOD % 1.0  # Clockwise, from twelve o'clock.
            start = 90 - 360 * turn  # Qt's angles run anticlockwise from three o'clock.
            painter.drawArc(ring, round(start * 16), -90 * 16)
        else:
            pen = QPen(QColor(colours.accent), 1.5)
            if status is Status.QUEUED:
                pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawEllipse(ring)
    painter.restore()


def _paint_mark(painter: QPainter, rect: QRectF, status: Status) -> None:
    """A tick or a cross, drawn as lines so that it is crisp at any size."""
    size = rect.width()
    pen = QPen(QColor(_ICON_GLYPH_COLOURS[status]), max(1.5, size * 0.11))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    def at(x: float, y: float) -> QPointF:
        return QPointF(rect.left() + x * size, rect.top() + y * size)

    path = QPainterPath()
    if status is Status.HOLDS:
        path.moveTo(at(0.30, 0.52))
        path.lineTo(at(0.44, 0.66))
        path.lineTo(at(0.71, 0.37))
    else:
        path.moveTo(at(0.35, 0.35))
        path.lineTo(at(0.65, 0.65))
        path.moveTo(at(0.65, 0.35))
        path.lineTo(at(0.35, 0.65))
    painter.drawPath(path)


def format_duration(seconds: Optional[float]) -> str:
    """E.g. "0.5 s", "56.3 s", "2 min 5 s"."""
    if seconds is None:
        return ""
    if seconds < 60:
        return f"{seconds:.1f} s"
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s"
