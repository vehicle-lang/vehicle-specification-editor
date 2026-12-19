from typing import Optional

from PyQt6.QtCore import QPoint, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QMouseEvent, QPainter
from PyQt6.QtWidgets import QSizePolicy, QToolTip, QWidget
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import STATUS_COLOURS
from vehicle_gui.verification.VerificationResults import display_name


class SubPropertyGrid(QWidget):
    """
    One square per sub-property, in index order, coloured by its status.
    Painted as a whole, as there may be thousands. Clicking a square chooses
    that sub-property.
    """

    address_chosen = pyqtSignal(object)  # PropertyAddress

    SQUARE = 14
    GAP = 3

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._squares: list[tuple[PropertyAddress, Status]] = []
        self.setMouseTracking(True)
        sizing = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sizing.setHeightForWidth(True)
        self.setSizePolicy(sizing)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def show_squares(self, squares: list[tuple[PropertyAddress, Status]]) -> None:
        resized = len(squares) != len(self._squares)
        self._squares = squares
        if resized:
            self.updateGeometry()
        self.update()

    # Layout

    def _columns(self, width: int) -> int:
        return max(1, (width + self.GAP) // (self.SQUARE + self.GAP))

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        rows = -(-len(self._squares) // self._columns(width))
        return max(0, rows * (self.SQUARE + self.GAP) - self.GAP)

    def sizeHint(self) -> QSize:
        return QSize(400, self.heightForWidth(400))

    def _square_at(self, point: QPoint) -> Optional[int]:
        pitch = self.SQUARE + self.GAP
        column, row = point.x() // pitch, point.y() // pitch
        columns = self._columns(self.width())
        if column >= columns or point.x() % pitch >= self.SQUARE or point.y() % pitch >= self.SQUARE:
            return None
        position = row * columns + column
        return position if 0 <= position < len(self._squares) else None

    # Painting and the mouse

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        columns = self._columns(self.width())
        pitch = self.SQUARE + self.GAP
        for position, (_address, status) in enumerate(self._squares):
            row, column = divmod(position, columns)
            colour = STATUS_COLOURS[status].accent if status is not Status.NOT_CHECKED else STATUS_COLOURS[status].background
            painter.setBrush(QColor(colour))
            painter.drawRoundedRect(QRectF(column * pitch, row * pitch, self.SQUARE, self.SQUARE), 3, 3)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        position = self._square_at(event.position().toPoint())
        if position is None:
            QToolTip.hideText()
            return
        address, status = self._squares[position]
        QToolTip.showText(event.globalPosition().toPoint(), f"{display_name(address)}: {status.label}", self)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        position = self._square_at(event.position().toPoint())
        if position is not None and event.button() == Qt.MouseButton.LeftButton:
            self.address_chosen.emit(self._squares[position][0])
