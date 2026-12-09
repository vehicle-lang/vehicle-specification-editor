"""The parts of a drawn query tree. Each paints itself from the shared `TreeState`, so a status change only repaints."""

import math
from collections import Counter
from typing import Optional, Protocol

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsSceneHoverEvent, QStyleOptionGraphicsItem, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.details.operator_meaning import meaning
from vehicle_gui.verification.details.plan_tree import Decided, Operator, QueryLeaf
from vehicle_gui.verification.details.QueryStatus import QueryStatus
from vehicle_gui.verification.details.QueryStyle import QUERY_COLOURS, QUERY_ORDER
from vehicle_gui.verification.details.tree_layout import Box, PropertyBox, QueryBlock, QueryBlockLayout
from vehicle_gui.verification.Status import Status
from vehicle_gui.components.instant_tooltip import hide_tooltip, show_tooltip_now
from vehicle_gui.verification.StatusStyle import STATUS_COLOURS, format_duration, paint_status_icon

# What a node is, for choosing it: ("query", id) for a query, or ("node", path) for the rest.
NodeKey = tuple


class TreeState(Protocol):
    """What the items show, and which of them is chosen."""

    property_label: str
    property_status: Status
    chosen: Optional[NodeKey]

    def query_status(self, query_id: int) -> QueryStatus: ...

    def query_time(self, query_id: int) -> Optional[float]: ...


def items_for(box: Box, state: TreeState) -> list["BoxItem"]:
    content = box.content
    if isinstance(content, PropertyBox):
        return [PropertyItem(box, state)]
    if isinstance(content, Operator):
        return [OperatorItem(box, state)]
    if isinstance(content, QueryLeaf):
        return [QueryItem(box, state)]
    if isinstance(content, QueryBlock):
        return [QueryBlockItem(box, state)]
    assert isinstance(content, Decided)
    return [DecidedItem(box, state)]


def _font(pixels: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    font = QFont()
    font.setPixelSize(int(pixels))
    font.setWeight(weight)
    return font


class BoxItem(QGraphicsItem):
    """A node, drawn in its box. Chosen with a click."""

    RADIUS = 8

    def __init__(self, box: Box, state: TreeState):
        super().__init__()
        self.box = box
        self.state = state
        self.setPos(box.rect.topLeft())
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def boundingRect(self) -> QRectF:
        # Room for the border and the shadow.
        return QRectF(0, 0, self.box.width, self.box.height).adjusted(-3, -3, 3, 6)

    def key_at(self, point: QPointF) -> Optional[NodeKey]:
        """What clicking at the point, in the item's coordinates, chooses."""
        return ("node", self.box.path)

    def _is_chosen(self, key: NodeKey) -> bool:
        return self.state.chosen == key

    def _card(self, painter: QPainter, background: str, border: str, chosen: bool, dashed: bool = False) -> QRectF:
        rect = QRectF(0, 0, self.box.width, self.box.height)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        _paint_shadow(painter, rect, self.RADIUS)
        pen = QPen(QColor(Colors.ACCENT if chosen else border), 2 if chosen else 1)
        if dashed and not chosen:
            pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(QColor(background))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), self.RADIUS, self.RADIUS)
        return rect


class PropertyItem(BoxItem):
    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        status = self.state.property_status
        rect = self._card(painter, Colors.SURFACE, Colors.BORDER_STRONG, self._is_chosen(self.key_at(QPointF())))
        paint_status_icon(painter, QRectF(14, (rect.height() - 22) / 2, 22, 22), status)
        painter.setPen(QColor(Colors.TEXT))
        painter.setFont(_font(13, QFont.Weight.DemiBold))
        painter.drawText(QRectF(46, 9, rect.width() - 56, 20), Qt.AlignmentFlag.AlignVCenter, self.state.property_label)
        painter.setPen(QColor(STATUS_COLOURS[status].text))
        painter.setFont(_font(13))
        painter.drawText(QRectF(46, 28, rect.width() - 56, 18), Qt.AlignmentFlag.AlignVCenter, status.label)


class OperatorItem(BoxItem):
    """A dark pill, so that the logic stands apart from the queries, with a question mark saying what it means."""

    HELP_SIZE = 15

    def __init__(self, box: Box, state: TreeState):
        super().__init__(box, state)
        help_mark = HelpMarkItem(self.HELP_SIZE, meaning(box.content), self)
        help_mark.setPos(box.width - self.HELP_SIZE - 9, (box.height - self.HELP_SIZE) / 2)

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        node: Operator = self.box.content
        rect = QRectF(0, 0, self.box.width, self.box.height)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        radius = rect.height() / 2
        _paint_shadow(painter, rect, radius)
        chosen = self._is_chosen(self.key_at(QPointF()))
        painter.setPen(QPen(QColor(Colors.ACCENT), 2) if chosen else Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.OPERATOR))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        painter.setPen(QColor(Colors.SURFACE))
        painter.setFont(_font(12, QFont.Weight.Bold))
        label = rect.adjusted(10, 0, -(self.HELP_SIZE + 12), 0)
        painter.drawText(label, Qt.AlignmentFlag.AlignCenter, node.kind)


class HelpMarkItem(QGraphicsItem):
    """A small question mark whose tooltip explains the item it is on."""

    def __init__(self, size: float, explanation: str, parent: QGraphicsItem):
        super().__init__(parent)
        self._size = size
        self.explanation = explanation
        self.setCursor(Qt.CursorShape.WhatsThisCursor)
        self.setAcceptHoverEvents(True)
        self._hovered = False

    def boundingRect(self) -> QRectF:
        return QRectF(0, 0, self._size, self._size)

    # The explanation is shown at once, not after the usual tooltip delay.

    def hoverEnterEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        self._hovered = True
        self.update()
        show_tooltip_now(self.explanation, event.screenPos(), event.widget())

    def hoverLeaveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        self._hovered = False
        self.update()
        hide_tooltip()

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.boundingRect().adjusted(0.75, 0.75, -0.75, -0.75)
        colour = QColor(Colors.SURFACE)
        colour.setAlphaF(1.0 if self._hovered else 0.65)
        painter.setPen(QPen(colour, 1.2))
        painter.setBrush(QColor(255, 255, 255, 40) if self._hovered else Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect)
        painter.setFont(_font(11, QFont.Weight.Bold))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "?")


class DecidedItem(BoxItem):
    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        node: Decided = self.box.content
        rect = self._card(painter, Colors.FIELD, Colors.BORDER, self._is_chosen(self.key_at(QPointF())))
        painter.setPen(QColor(Colors.TEXT_SECONDARY))
        painter.setFont(_font(13))
        text = f"Decided while compiling: {'true' if node.value else 'false'}.\nNo queries were needed."
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class QueryItem(BoxItem):
    def key_at(self, point: QPointF) -> Optional[NodeKey]:
        return ("query", self.box.content.query_id)

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        query_id = self.box.content.query_id
        status = self.state.query_status(query_id)
        colours = QUERY_COLOURS[status]
        faded = status in (QueryStatus.NOT_NEEDED, QueryStatus.NOT_RUN, QueryStatus.NOT_CHECKED, QueryStatus.QUEUED)
        rect = self._card(
            painter, colours.background, colours.accent if not faded else Colors.BORDER, self._is_chosen(self.key_at(QPointF())), faded
        )
        painter.setPen(QColor(Colors.TEXT if not faded else Colors.TEXT_SECONDARY))
        painter.setFont(_font(13, QFont.Weight.DemiBold))
        painter.drawText(QRectF(12, 8, rect.width() - 24, 18), Qt.AlignmentFlag.AlignVCenter, f"Query {query_id}")
        painter.setFont(_font(12.5))
        painter.drawText(
            QRectF(12, 8, rect.width() - 24, 18),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            format_duration(self.state.query_time(query_id)),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colours.accent))
        painter.drawEllipse(QRectF(12, 36, 8, 8))
        painter.setPen(QColor(colours.text))
        painter.drawText(QRectF(26, 31, rect.width() - 36, 18), Qt.AlignmentFlag.AlignVCenter, status.label)


class QueryBlockItem(BoxItem):
    """Many queries: a summary, the few that matter by themselves, and a square for each."""

    L = QueryBlockLayout

    def __init__(self, box: Box, state: TreeState):
        super().__init__(box, state)
        self.setAcceptHoverEvents(True)

    @property
    def _ids(self) -> tuple[int, ...]:
        return self.box.content.query_ids

    def _pinned(self) -> list[int]:
        return [query for query in self._ids if self.state.query_status(query).is_pinned]

    def _grid_top(self) -> float:
        pinned = len(self._pinned())
        rows = min(pinned, self.L.MAX_PINNED) + (1 if pinned > self.L.MAX_PINNED else 0)
        return self.L.PADDING + self.L.SUMMARY + rows * self.L.ROW + 8

    @classmethod
    def size(cls, ids: tuple[int, ...], state: TreeState) -> tuple[float, float]:
        """The width and height that fit what the block shows, given where its queries have got to."""
        statuses = [state.query_status(query) for query in ids]
        pinned = [query for query, status in zip(ids, statuses) if status.is_pinned]
        widths = [
            cls.L.grid_width(len(ids)),
            QFontMetricsF(_summary_font()).horizontalAdvance(_summary(ids)),
            _legend_width(Counter(statuses)),
        ]
        row_metrics = QFontMetricsF(_row_font())
        for query in pinned[: cls.L.MAX_PINNED]:
            status = state.query_status(query)
            widths.append(
                16 + row_metrics.horizontalAdvance(f"Query {query} · {status.label}")
                + 16 + row_metrics.horizontalAdvance(format_duration(state.query_time(query)))
            )
        if len(pinned) > cls.L.MAX_PINNED:
            widths.append(8 + row_metrics.horizontalAdvance(_more(len(pinned) - cls.L.MAX_PINNED)))
        return math.ceil(2 * cls.L.PADDING + max(widths)), cls.L.height(len(ids), len(pinned))

    def _square(self, position: int) -> QRectF:
        row, column = divmod(position, self.L.columns(len(self._ids)))
        pitch = self.L.SQUARE + self.L.GAP
        return QRectF(self.L.PADDING + column * pitch, self._grid_top() + row * pitch, self.L.SQUARE, self.L.SQUARE)

    def key_at(self, point: QPointF) -> Optional[NodeKey]:
        top = self.L.PADDING + self.L.SUMMARY
        pinned = self._pinned()[: self.L.MAX_PINNED]
        if top <= point.y() < top + len(pinned) * self.L.ROW:
            return ("query", pinned[int((point.y() - top) // self.L.ROW)])
        for position, query in enumerate(self._ids):
            if self._square(position).adjusted(-1, -1, 1, 1).contains(point):
                return ("query", query)
        return None

    def hoverMoveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        key = self.key_at(event.pos())
        if key is None:
            self.setToolTip("")
        else:
            status = self.state.query_status(key[1])
            self.setToolTip(f"Query {key[1]} · {status.label} {format_duration(self.state.query_time(key[1]))}".strip())

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        rect = self._card(painter, Colors.SURFACE, Colors.BORDER_STRONG, False)
        statuses = {query: self.state.query_status(query) for query in self._ids}
        counts = Counter(statuses.values())
        width = rect.width() - 2 * self.L.PADDING

        # Only the number: the legend below has the count of each kind.
        painter.setPen(QColor(Colors.TEXT))
        painter.setFont(_summary_font())
        painter.drawText(
            QRectF(self.L.PADDING, self.L.PADDING, width, self.L.SUMMARY), Qt.AlignmentFlag.AlignVCenter, _summary(self._ids)
        )

        pinned = self._pinned()
        y = self.L.PADDING + self.L.SUMMARY
        painter.setFont(_row_font())
        for query in pinned[: self.L.MAX_PINNED]:
            status = statuses[query]
            row = QRectF(self.L.PADDING, y + 1, width, self.L.ROW - 2)
            chosen = self._is_chosen(("query", query))
            painter.setPen(QPen(QColor(Colors.ACCENT), 1.5) if chosen else Qt.PenStyle.NoPen)
            painter.setBrush(QColor(QUERY_COLOURS[status].background))
            painter.drawRoundedRect(row, 5, 5)
            painter.setPen(QColor(QUERY_COLOURS[status].text))
            text = f"Query {query} · {status.label}"
            painter.drawText(row.adjusted(8, 0, -8, 0), Qt.AlignmentFlag.AlignVCenter, text)
            painter.drawText(
                row.adjusted(8, 0, -8, 0),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
                format_duration(self.state.query_time(query)),
            )
            y += self.L.ROW
        if len(pinned) > self.L.MAX_PINNED:
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            painter.drawText(
                QRectF(self.L.PADDING + 8, y, width, self.L.ROW),
                Qt.AlignmentFlag.AlignVCenter,
                _more(len(pinned) - self.L.MAX_PINNED),
            )

        for position, query in enumerate(self._ids):
            square = self._square(position)
            status = statuses[query]
            colours = QUERY_COLOURS[status]
            painter.setPen(QPen(QColor(Colors.ACCENT), 2) if self._is_chosen(("query", query)) else Qt.PenStyle.NoPen)
            faded = colours.background == Colors.SURFACE
            painter.setBrush(QColor(Colors.DIVIDER if faded and status is not QueryStatus.QUEUED else colours.accent))
            painter.drawRoundedRect(square, 2.5, 2.5)

        legend_top = self._grid_top() + self.L.grid_height(len(self._ids)) + 8
        x = float(self.L.PADDING)
        painter.setFont(_legend_font())
        metrics = QFontMetricsF(_legend_font())
        for status, label in _legend(counts):
            colours = QUERY_COLOURS[status]
            faded = colours.background == Colors.SURFACE and status is not QueryStatus.QUEUED
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(Colors.DIVIDER if faded else colours.accent))
            painter.drawRoundedRect(QRectF(x, legend_top + 5, 10, 10), 2, 2)
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            text_width = metrics.horizontalAdvance(label)
            painter.drawText(QRectF(x + 14, legend_top, text_width + 2, self.L.LEGEND), Qt.AlignmentFlag.AlignVCenter, label)
            x += _LEGEND_MARK + text_width + _LEGEND_GAP


# Functions, as a font can't be made before the application.
def _summary_font() -> QFont:
    return _font(13, QFont.Weight.DemiBold)


def _row_font() -> QFont:
    return _font(13)


def _legend_font() -> QFont:
    return _font(12.5)


_LEGEND_MARK = 14  # A square and the space after it.
_LEGEND_GAP = 14  # Between one entry and the next.


def _summary(ids: tuple[int, ...]) -> str:
    return f"{len(ids)} queries"


def _more(count: int) -> str:
    return f"and {count} more"


def _legend(counts: Counter) -> list[tuple[QueryStatus, str]]:
    return [(status, f"{status.label} {counts[status]}") for status in QUERY_ORDER if counts[status]]


def _legend_width(counts: Counter) -> float:
    metrics = QFontMetricsF(_legend_font())
    entries = [_LEGEND_MARK + metrics.horizontalAdvance(label) for _status, label in _legend(counts)]
    return sum(entries) + _LEGEND_GAP * max(len(entries) - 1, 0)


class EdgesItem(QGraphicsItem):
    """The lines from each node down to its children, with rounded elbows."""

    ELBOW = 8

    def __init__(self, root: Box):
        super().__init__()
        self._path = QPainterPath()
        for box in root.all():
            for child in box.children:
                self._add_edge(QPointF(box.rect.center().x(), box.rect.bottom()), QPointF(child.rect.center().x(), child.rect.top()))
        self.setZValue(-1)

    def _add_edge(self, start: QPointF, end: QPointF) -> None:
        middle = (start.y() + end.y()) / 2
        self._path.moveTo(start)
        across = end.x() - start.x()
        if abs(across) < 1:
            self._path.lineTo(end)
            return
        elbow = min(self.ELBOW, abs(across) / 2, (end.y() - start.y()) / 2)
        direction = 1 if across > 0 else -1
        self._path.lineTo(start.x(), middle - elbow)
        self._path.quadTo(start.x(), middle, start.x() + direction * elbow, middle)
        self._path.lineTo(end.x() - direction * elbow, middle)
        self._path.quadTo(end.x(), middle, end.x(), middle + elbow)
        self._path.lineTo(end)

    def boundingRect(self) -> QRectF:
        return self._path.boundingRect().adjusted(-2, -2, 2, 2)

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: Optional[QWidget] = None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(Colors.EDGE), 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self._path)


def _paint_shadow(painter: QPainter, rect: QRectF, radius: float) -> None:
    """A soft shadow under a card, so that it stands off the canvas."""
    painter.setPen(Qt.PenStyle.NoPen)
    for spread, alpha in ((3.0, 10), (1.5, 16)):
        painter.setBrush(QColor(16, 24, 40, alpha))
        painter.drawRoundedRect(rect.adjusted(-spread / 2, spread / 2, spread / 2, spread * 1.2), radius + spread / 2, radius + spread / 2)
