import math
from dataclasses import dataclass
from typing import Optional

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPaintEvent, QPen, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget

from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.VariableRenderer import VariableRenderer
from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import mono_font


@dataclass(frozen=True)
class Encounter:
    """
    ACAS Xu's inputs, in the order and units of Vehicle's example: angles are
    in radians, counter-clockwise from the ownship's heading.
    """

    distance: float  # ρ, metres
    angle: float  # θ, to the intruder
    heading: float  # ψ, the intruder's
    own_speed: float  # metres per second
    intruder_speed: float

    @classmethod
    def of(cls, data: np.ndarray) -> "Encounter":
        return cls(*(float(value) for value in data))


class AcasXuRenderer(VariableRenderer):
    """
    ACAS Xu's five inputs as the encounter they describe, seen from above:
    the ownship heading up the page, the intruder at distance ρ and angle θ
    from that heading, flying at heading ψ, each with its speed as an arrow.
    The values must be unnormalised, as `UnnormalisedInputVector` is in
    Vehicle's example; normalised values draw a meaningless encounter.
    """

    HEIGHT = 290
    """How tall the picture is, in pixels."""

    @staticmethod
    def name() -> str:
        return "ACAS Xu Encounter"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        if tensor_shape(variable_type) != (5,):
            return (
                "Can only draw ACAS Xu's five inputs (the intruder's distance, angle and heading, "
                "and the two speeds), e.g. Tensor Real [5]"
            )
        return None

    def __init__(self):
        self._scene = _EncounterView()

    @property
    def widget(self) -> QWidget:
        return self._scene

    def render(self, data: np.ndarray) -> None:
        self._scene.show_encounter(Encounter.of(data))


class _EncounterView(QWidget):
    """The picture of the encounter on the left, not to scale, and its values on the right."""

    HEIGHT = AcasXuRenderer.HEIGHT
    PICTURE = 290  # The picture's width.
    MARGIN = 34  # Around the aircraft, for the arrows and labels.
    PLANE = 11  # Half an aircraft's length.

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self.HEIGHT)
        self._encounter: Optional[Encounter] = None
        self.setToolTip("Seen from above, not to scale. Angles are counter-clockwise from the ownship's heading.")

    def show_encounter(self, encounter: Encounter) -> None:
        self._encounter = encounter
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(self.PICTURE + 280, self.HEIGHT)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._encounter is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_picture(painter, self._encounter, QRectF(0, 0, self.PICTURE, self.HEIGHT))
        self._paint_values(painter, self._encounter, QRectF(self.PICTURE + 16, 6, 260, self.HEIGHT - 12))
        painter.end()

    def _paint_picture(self, painter: QPainter, encounter: Encounter, area: QRectF) -> None:
        painter.fillRect(area, QColor(Colors.CANVAS))
        # The two aircraft a fixed distance apart on the page, placed so that both fit.
        to_intruder = _direction(encounter.angle)
        inner = area.adjusted(self.MARGIN, self.MARGIN, -self.MARGIN, -self.MARGIN)
        span = min(inner.width(), inner.height()) * 0.62
        low_x, high_x = min(0.0, to_intruder.x()), max(0.0, to_intruder.x())
        low_y, high_y = min(0.0, to_intruder.y()), max(0.0, to_intruder.y())
        centre = inner.center()
        own = QPointF(centre.x() - (low_x + high_x) / 2 * span, centre.y() - (low_y + high_y) / 2 * span)
        intruder = own + to_intruder * span

        fastest = max(encounter.own_speed, encounter.intruder_speed, 1e-9)
        arrow = span * 0.55

        # ρ: the line between them.
        painter.setPen(QPen(QColor(Colors.EDGE), 1.2, Qt.PenStyle.DashLine))
        painter.drawLine(own, intruder)
        _label(painter, (own + intruder) / 2 + _normal(own, intruder) * 12, "ρ", Colors.TEXT_SECONDARY)

        # θ: from the ownship's heading to the intruder.
        heading_up = QPointF(0, -1)
        painter.setPen(QPen(QColor(Colors.EDGE), 1, Qt.PenStyle.DotLine))
        painter.drawLine(own, own + heading_up * span * 0.8)
        _arc(painter, own, 26, 0.0, encounter.angle, Colors.ACCENT_TEXT)
        _label(painter, own + _direction(_normalised(encounter.angle) / 2) * 40, "θ", Colors.ACCENT_TEXT)

        # ψ: the intruder's heading, from a line parallel to the ownship's.
        painter.setPen(QPen(QColor(Colors.EDGE), 1, Qt.PenStyle.DotLine))
        painter.drawLine(intruder, intruder + heading_up * span * 0.45)
        _arc(painter, intruder, 22, 0.0, encounter.heading, Colors.FAILS_TEXT)
        _label(painter, intruder + _direction(_normalised(encounter.heading) / 2) * 36, "ψ", Colors.FAILS_TEXT)

        # The aircraft, each with its speed.
        _arrow(painter, own, heading_up, arrow * encounter.own_speed / fastest, Colors.ACCENT)
        _arrow(painter, intruder, _direction(encounter.heading), arrow * encounter.intruder_speed / fastest, Colors.FAILS)
        _plane(painter, own, 0.0, self.PLANE, Colors.ACCENT)
        _plane(painter, intruder, encounter.heading, self.PLANE, Colors.FAILS)

    def _paint_values(self, painter: QPainter, encounter: Encounter, area: QRectF) -> None:
        rows = [
            ("ρ", "Distance to intruder", f"{encounter.distance:.6g} m"),
            ("θ", "Angle to intruder", _angle_text(encounter.angle)),
            ("ψ", "Intruder's heading", _angle_text(encounter.heading)),
            ("", "Own speed", f"{encounter.own_speed:.6g} m/s"),
            ("", "Intruder's speed", f"{encounter.intruder_speed:.6g} m/s"),
        ]
        label_font = QFont()
        label_font.setPixelSize(13)
        value_font = mono_font(13)
        y = area.top()
        for symbol, label, value in rows:
            painter.setFont(label_font)
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            painter.drawText(QRectF(area.left(), y, area.width(), 18), Qt.AlignmentFlag.AlignVCenter, f"{label} {symbol}".strip())
            painter.setFont(value_font)
            painter.setPen(QColor(Colors.TEXT))
            painter.drawText(QRectF(area.left(), y + 18, area.width(), 20), Qt.AlignmentFlag.AlignVCenter, value)
            y += 44
        legend_y = y + 2
        for colour, text in ((Colors.ACCENT, "Ownship"), (Colors.FAILS, "Intruder")):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colour))
            painter.drawEllipse(QRectF(area.left(), legend_y + 4, 9, 9))
            painter.setFont(label_font)
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            painter.drawText(QRectF(area.left() + 14, legend_y, 100, 17), Qt.AlignmentFlag.AlignVCenter, text)
            legend_y += 20


def _direction(angle: float) -> QPointF:
    """A unit step at the angle counter-clockwise from up the page (y grows downwards)."""
    return QPointF(-math.sin(angle), -math.cos(angle))


def _normalised(angle: float) -> float:
    """The same angle, from -π to π."""
    return math.atan2(math.sin(angle), math.cos(angle))


def _normal(start: QPointF, end: QPointF) -> QPointF:
    """A unit step at right angles to the line, for a label beside it."""
    dx, dy = end.x() - start.x(), end.y() - start.y()
    length = math.hypot(dx, dy) or 1.0
    return QPointF(dy / length, -dx / length)


def _angle_text(angle: float) -> str:
    return f"{angle:.4g} rad ({math.degrees(angle):.1f}°)"


def _arc(painter: QPainter, centre: QPointF, radius: float, start: float, end: float, colour: str) -> None:
    """From the angle `start` to `end`, both counter-clockwise from up, the short way round."""
    # Qt measures from 3 o'clock, counter-clockwise, in sixteenths of a degree.
    span = math.degrees(_normalised(end - start))
    rect = QRectF(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
    painter.setPen(QPen(QColor(colour), 1.4))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(rect, round((90 + math.degrees(start)) * 16), round(span * 16))


def _arrow(painter: QPainter, origin: QPointF, direction: QPointF, length: float, colour: str) -> None:
    if length < 1:
        return
    tip = origin + direction * length
    painter.setPen(QPen(QColor(colour), 2))
    painter.drawLine(origin, tip)
    side = QPointF(-direction.y(), direction.x())
    head = QPolygonF([tip, tip - direction * 8 + side * 4, tip - direction * 8 - side * 4])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(colour))
    painter.drawPolygon(head)


def _plane(painter: QPainter, centre: QPointF, heading: float, size: float, colour: str) -> None:
    """An aircraft seen from above, nose along the heading."""
    path = QPainterPath()
    # Drawn nose up, then turned: fuselage, wings and tail.
    points = [(0, -1), (0.14, -0.5), (0.14, -0.15), (1, 0.25), (1, 0.4), (0.14, 0.2), (0.12, 0.7),
              (0.45, 0.95), (0.45, 1.05), (0, 0.95)]
    outline = points + [(-x, y) for x, y in reversed(points)]
    cos, sin = math.cos(heading), math.sin(heading)
    turned = [QPointF(centre.x() + size * (x * cos + y * sin), centre.y() + size * (-x * sin + y * cos)) for x, y in outline]
    path.addPolygon(QPolygonF(turned))
    painter.setPen(QPen(QColor(Colors.SURFACE), 1))
    painter.setBrush(QColor(colour))
    painter.drawPath(path)


def _label(painter: QPainter, centre: QPointF, text: str, colour: str) -> None:
    font = QFont()
    font.setPixelSize(14)
    font.setItalic(True)
    painter.setFont(font)
    painter.setPen(QColor(colour))
    painter.drawText(QRectF(centre.x() - 10, centre.y() - 10, 20, 20), Qt.AlignmentFlag.AlignCenter, text)
