from typing import Hashable, Optional

from PyQt6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QHelpEvent, QMouseEvent, QPainter, QPaintEvent, QTextCursor, QTextFormat
from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget
from vehicle_lang.error import VehicleUserError

from vehicle_gui.language_server.tokens import SemanticToken
from vehicle_gui.specification.LineMarker import LineMarker, paint_marker
from vehicle_gui.specification.SemanticHighlighter import ERROR_COLOUR, SemanticHighlighter

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import CODE_FONT_SIZE, mono_font

_ERROR_LINE = QColor("#FEF3F2")
_CURRENT_LINE = QColor("#F7F8FA")


class CodeEditor(QPlainTextEdit):
    """
    The specification's text, coloured as the language server says, with
    line numbers. Errors are underlined, their lines tinted and marked in the
    margin, and explained when the mouse is over them. Other markers, e.g.
    properties' results, can be put in the margin too, and follow their
    lines as the text is edited.
    """

    marker_clicked = pyqtSignal(object)  # The marker's key.

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodeEditor")
        self.setFont(mono_font(CODE_FONT_SIZE))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setPlaceholderText("Write your Vehicle specification here…")

        self._gutter = _Gutter(self)
        # Each marker with a cursor at its line, which moves as text is added or removed above it.
        self._markers: dict[Hashable, tuple[LineMarker, QTextCursor]] = {}
        self.highlighter = SemanticHighlighter(self.document())

        self.blockCountChanged.connect(lambda _count: self._update_gutter_width())
        self.updateRequest.connect(self._update_gutter)
        self.cursorPositionChanged.connect(self._update_line_highlights)
        self._update_gutter_width()
        self._update_line_highlights()

        self.setMouseTracking(True)
        self.viewport().installEventFilter(self)

    def show_tokens(self, tokens: list[SemanticToken]) -> None:
        self.highlighter.set_tokens(tokens)

    # Markers

    def set_markers(self, markers: list[LineMarker]) -> None:
        """Shows these markers in the margin, and no others."""
        previous = self._markers
        self._markers = {}
        for marker in markers:
            kept = previous.get(marker.key)
            if kept is not None and kept[0].line == marker.line:
                cursor = kept[1]  # Still where it was put, even if lines above have changed since.
            else:
                cursor = QTextCursor(self.document().findBlockByNumber(max(marker.line - 1, 0)))
            self._markers[marker.key] = (marker, cursor)
        self._gutter.update()

    def _marker_on(self, line: int) -> Optional[LineMarker]:
        """The marker on a line, counted from 1, as the text is now."""
        for marker, cursor in self._markers.values():
            if cursor.blockNumber() + 1 == line:
                return marker
        return None

    def marker_at(self, y: float) -> Optional[LineMarker]:
        """The marker beside the point in the margin, if any."""
        cursor = self.cursorForPosition(self.viewport().mapFromParent(self._gutter.mapToParent(QPoint(0, int(y)))))
        return self._marker_on(cursor.blockNumber() + 1)

    # Errors

    def show_errors(self, errors: list[VehicleUserError]) -> None:
        """Marks these errors, and no others."""
        self.highlighter.set_errors(errors)
        self._update_line_highlights()
        self._gutter.update()

    def show_line(self, line: int) -> None:
        """Puts the cursor at the start of a line, counted from 1, and scrolls to it."""
        block = self.document().findBlockByNumber(max(line - 1, 0))
        self.setTextCursor(QTextCursor(block))
        self.centerCursor()
        self.setFocus()

    def show_error(self, error: VehicleUserError) -> None:
        """Selects the text the error is about, and scrolls to it."""
        provenance = error.provenance
        if provenance is None:
            return
        document = self.document()
        start = document.findBlockByNumber(provenance.lineno - 1).position() + provenance.col_offset - 1
        end = document.findBlockByNumber(provenance.end_lineno - 1).position() + provenance.end_col_offset - 1
        cursor = QTextCursor(document)
        cursor.setPosition(max(start, 0))
        cursor.setPosition(max(end, start), QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cursor)
        self.centerCursor()
        self.setFocus()

    def _error_lines(self) -> set[int]:
        """The lines, counted from 1, that errors start on."""
        return {line for line, errors in self.highlighter.line_errors.items() if errors}

    def eventFilter(self, obj, event):
        """Explains the error under the mouse."""
        if event.type() == event.Type.MouseMove:
            cursor = self.cursorForPosition(event.position().toPoint())
            line = cursor.blockNumber() + 1
            column = cursor.positionInBlock() + 1
            messages = [
                error.problem + (f"\n\nSuggested fix: {error.fix}" if error.fix else "")
                for error in self.highlighter.line_errors.get(line, [])
                if error.provenance.col_offset <= column <= error.provenance.end_col_offset
            ]
            if messages:
                QToolTip.showText(event.globalPosition().toPoint(), "\n\n".join(messages))
            else:
                QToolTip.hideText()
        return super().eventFilter(obj, event)

    # Line highlights

    def _update_line_highlights(self) -> None:
        selections = [self._line_highlight(self.textCursor(), _CURRENT_LINE)]
        for line in self._error_lines():
            block = self.document().findBlockByNumber(line - 1)
            selections.append(self._line_highlight(QTextCursor(block), _ERROR_LINE))
        self.setExtraSelections(selections)

    @staticmethod
    def _line_highlight(cursor: QTextCursor, colour: QColor) -> QTextEdit.ExtraSelection:
        selection = QTextEdit.ExtraSelection()
        selection.format.setBackground(colour)
        selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
        selection.cursor = QTextCursor(cursor)
        selection.cursor.clearSelection()
        return selection

    # The gutter

    def gutter_width(self) -> int:
        digits = len(str(max(1, self.blockCount())))
        return _Gutter.MARK_SPACE + self.fontMetrics().horizontalAdvance("9") * max(digits, 3) + _Gutter.PADDING * 2

    def _update_gutter_width(self) -> None:
        self.setViewportMargins(self.gutter_width() + _Gutter.TEXT_GAP, 0, 0, 0)

    def _update_gutter(self, rect: QRect, dy: int) -> None:
        if dy:
            self._gutter.scroll(0, dy)
        else:
            self._gutter.update(0, rect.y(), self._gutter.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        contents = self.contentsRect()
        self._gutter.setGeometry(QRect(contents.left(), contents.top(), self.gutter_width(), contents.height()))

    def paint_gutter(self, event: QPaintEvent) -> None:
        painter = QPainter(self._gutter)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(self.font())  # The same fixed-width font as the text, so the numbers line up.
        painter.fillRect(event.rect(), QColor(Colors.SURFACE))
        painter.setPen(QColor(Colors.DIVIDER))
        right = self._gutter.width() - 1
        painter.drawLine(right, event.rect().top(), right, event.rect().bottom())

        error_lines = self._error_lines()
        markers = {cursor.blockNumber() + 1: marker for marker, cursor in self._markers.values()}
        line_height = self.fontMetrics().height()
        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        while block.isValid() and top <= event.rect().bottom():
            bottom = top + self.blockBoundingRect(block).height()
            if block.isVisible() and bottom >= event.rect().top():
                line = block.blockNumber() + 1
                mark = QRectF(_Gutter.PADDING, top + (line_height - 8) / 2, 8, 8)
                if line in error_lines:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(ERROR_COLOUR)
                    painter.drawEllipse(mark)
                elif line in markers:
                    paint_marker(painter, mark, markers[line].shape, markers[line].colour, markers[line].stale)
                painter.setPen(QColor(Colors.UNDECIDED))
                painter.drawText(
                    0, int(top), self._gutter.width() - _Gutter.PADDING, line_height,
                    Qt.AlignmentFlag.AlignRight, str(line),
                )
            block = block.next()
            top = bottom


class _Gutter(QWidget):
    """The margin left of the text: line numbers, and marks on lines with errors or markers."""

    PADDING = 8
    MARK_SPACE = 14
    TEXT_GAP = 10

    def __init__(self, editor: CodeEditor):
        super().__init__(editor)
        self._editor = editor
        self.setMouseTracking(True)  # To show the hand over markers.

    def sizeHint(self) -> QSize:
        return QSize(self._editor.gutter_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        self._editor.paint_gutter(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        marker = self._editor.marker_at(event.position().y())
        if marker is not None and event.button() == Qt.MouseButton.LeftButton:
            self._editor.marker_clicked.emit(marker.key)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        marker = self._editor.marker_at(event.position().y())
        self.setCursor(Qt.CursorShape.PointingHandCursor if marker is not None else Qt.CursorShape.ArrowCursor)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            assert isinstance(event, QHelpEvent)
            marker = self._editor.marker_at(event.pos().y())
            if marker is not None:
                QToolTip.showText(event.globalPos(), marker.tooltip, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)
