from PyQt6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPainter, QPaintEvent
from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from vehicle_gui.theme.Colors import Colors


class NumberedTextEdit(QPlainTextEdit):
    """
    Text with its lines numbered in a margin on the left. Subclasses can
    leave room left of the numbers, MARK_SPACE, and draw marks there by
    overriding paint_mark.
    """

    PADDING = 8
    TEXT_GAP = 10
    MARK_SPACE = 0

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.gutter = _Gutter(self)
        self.blockCountChanged.connect(lambda _count: self._update_gutter_width())
        self.updateRequest.connect(self._update_gutter)
        self._update_gutter_width()

    def paint_mark(self, painter: QPainter, line: int, rect: QRectF) -> None:
        """Draws the mark, if any, for a line counted from 1, in the 8 by 8 rect left of its number."""

    def line_at(self, y: float) -> int:
        """The line, counted from 1, beside a point in the margin."""
        cursor = self.cursorForPosition(self.viewport().mapFromParent(self.gutter.mapToParent(QPoint(0, int(y)))))
        return cursor.blockNumber() + 1

    def gutter_width(self) -> int:
        digits = len(str(max(1, self.blockCount())))
        return self.MARK_SPACE + self.fontMetrics().horizontalAdvance("9") * max(digits, 3) + self.PADDING * 2

    def _update_gutter_width(self) -> None:
        self.setViewportMargins(self.gutter_width() + self.TEXT_GAP, 0, 0, 0)

    def _update_gutter(self, rect: QRect, dy: int) -> None:
        if dy:
            self.gutter.scroll(0, dy)
        else:
            self.gutter.update(0, rect.y(), self.gutter.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:  # The numbers' width depends on the font.
            self._update_gutter_width()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        contents = self.contentsRect()
        self.gutter.setGeometry(QRect(contents.left(), contents.top(), self.gutter_width(), contents.height()))

    def paint_gutter(self, event: QPaintEvent) -> None:
        painter = QPainter(self.gutter)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(self.font())  # The same fixed-width font as the text, so the numbers line up.
        painter.fillRect(event.rect(), QColor(Colors.SURFACE))
        painter.setPen(QColor(Colors.DIVIDER))
        right = self.gutter.width() - 1
        painter.drawLine(right, event.rect().top(), right, event.rect().bottom())

        line_height = self.fontMetrics().height()
        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        while block.isValid() and top <= event.rect().bottom():
            bottom = top + self.blockBoundingRect(block).height()
            if block.isVisible() and bottom >= event.rect().top():
                line = block.blockNumber() + 1
                self.paint_mark(painter, line, QRectF(self.PADDING, top + (line_height - 8) / 2, 8, 8))
                painter.setPen(QColor(Colors.UNDECIDED))
                painter.drawText(
                    0, int(top), self.gutter.width() - self.PADDING, line_height,
                    Qt.AlignmentFlag.AlignRight, str(line),
                )
            block = block.next()
            top = bottom


class _Gutter(QWidget):
    """The margin left of the text, painted by its editor."""

    def __init__(self, editor: NumberedTextEdit):
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self._editor.gutter_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        self._editor.paint_gutter(event)
