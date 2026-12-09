"""How each status is drawn: its colours, and the round icon used in lists."""

from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen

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


def paint_status_icon(painter: QPainter, rect: QRectF, status: Status) -> None:
    """
    A small round icon: a tinted disc with a glyph for a decided or undecided
    property, a part-blue ring while verifying, a dashed ring while waiting,
    and a plain ring if not checked.
    """
    colours = STATUS_COLOURS[status]
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    if colours.glyph is not None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colours.background))
        painter.drawEllipse(rect)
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
            painter.drawArc(ring, 90 * 16, -90 * 16)
        else:
            pen = QPen(QColor(colours.accent), 1.5)
            if status is Status.QUEUED:
                pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawEllipse(ring)
    painter.restore()


def format_duration(seconds: Optional[float]) -> str:
    """E.g. "0.5 s", "56.3 s", "2 min 5 s"."""
    if seconds is None:
        return ""
    if seconds < 60:
        return f"{seconds:.1f} s"
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s"
