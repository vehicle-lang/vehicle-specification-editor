from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QAbstractButton, QButtonGroup, QFrame, QHBoxLayout, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.PropertyFilter import Filter

# The colour of each filter's count, so that the tiles also say how things stand.
_COUNT_COLOURS = {
    Filter.ALL: Colors.TEXT,
    Filter.FAILS: Colors.FAILS_TEXT,
    Filter.HOLDS: Colors.HOLDS_TEXT,
    Filter.OTHER: Colors.TEXT_SECONDARY,
}


class FilterTiles(QFrame):
    """
    The property list's filters, in a row: each a tile with how many
    properties it shows above its name. Exactly one is chosen.
    """

    chosen = pyqtSignal(object)  # Filter

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("FilterTiles")
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._tiles: dict[Filter, _Tile] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(3)
        for filter_ in Filter:
            tile = _Tile(filter_, self)
            tile.setChecked(filter_ is Filter.ALL)
            tile.clicked.connect(lambda _checked, chosen=filter_: self.chosen.emit(chosen))
            self._group.addButton(tile)
            layout.addWidget(tile, 1)
            self._tiles[filter_] = tile

    def set_count(self, filter_: Filter, count: int) -> None:
        self._tiles[filter_].set_count(count)


class _Tile(QAbstractButton):
    """A filter's count, coloured by what it counts, above its name."""

    HEIGHT = 44
    RADIUS = 6

    def __init__(self, filter_: Filter, parent: QWidget):
        super().__init__(parent)
        self._filter = filter_
        self._count = 0
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setToolTip(f"Show {'all properties' if filter_ is Filter.ALL else f'the properties: {filter_.value}'}")

    def set_count(self, count: int) -> None:
        self._count = count
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(48, self.HEIGHT)

    def minimumSizeHint(self) -> QSize:
        return QSize(40, self.HEIGHT)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isChecked():
            painter.setPen(QPen(QColor(Colors.BORDER), 1))
            painter.setBrush(QColor(Colors.SURFACE))
            painter.drawRoundedRect(bounds, self.RADIUS, self.RADIUS)
        elif self.underMouse():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(Colors.BORDER))
            painter.drawRoundedRect(bounds, self.RADIUS, self.RADIUS)

        count_font = QFont(self.font())
        count_font.setPixelSize(16)
        count_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(count_font)
        painter.setPen(QColor(_COUNT_COLOURS[self._filter] if self._count else Colors.UNDECIDED))
        painter.drawText(QRectF(0, 5, self.width(), 20), Qt.AlignmentFlag.AlignCenter, f"{self._count:,}")

        label_font = QFont(self.font())
        label_font.setPixelSize(11)
        label_font.setWeight(QFont.Weight.DemiBold if self.isChecked() else QFont.Weight.Medium)
        painter.setFont(label_font)
        painter.setPen(QColor(Colors.TEXT if self.isChecked() else Colors.TEXT_SECONDARY))
        painter.drawText(QRectF(0, 24, self.width(), 16), Qt.AlignmentFlag.AlignCenter, self._filter.value)
