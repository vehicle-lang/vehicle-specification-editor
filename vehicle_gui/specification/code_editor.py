from typing import Hashable, Optional

from PyQt6.QtCore import QEvent, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QHelpEvent, QMouseEvent, QPainter, QTextCursor, QTextFormat
from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget
from vehicle_lang import VehicleUserError

from vehicle_gui.components.NumberedTextEdit import NumberedTextEdit
from vehicle_gui.language_server.tokens import SemanticToken
from vehicle_gui.specification.LineMarker import LineMarker, paint_marker
from vehicle_gui.specification.SemanticHighlighter import ERROR_COLOUR, SemanticHighlighter

from vehicle_gui.theme.stylesheet import CODE_FONT_SIZE, mono_font

_ERROR_LINE = QColor("#FEF3F2")
_CURRENT_LINE = QColor("#F7F8FA")


class CodeEditor(NumberedTextEdit):
    """
    The specification's text, coloured as the language server says, with
    line numbers. Errors are underlined, their lines tinted and marked in the
    margin, and explained when the mouse is over them. Other markers, e.g.
    properties' results, can be put in the margin too, and follow their
    lines as the text is edited.
    """

    marker_clicked = pyqtSignal(object)  # The marker's key.
    MARK_SPACE = 14

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodeEditor")
        self.setFont(mono_font(CODE_FONT_SIZE))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setPlaceholderText("Write your Vehicle specification here…")

        # Each marker with a cursor at its line, which moves as text is added or removed above it.
        self._markers: dict[Hashable, tuple[LineMarker, QTextCursor]] = {}
        self.highlighter = SemanticHighlighter(self.document())

        self.cursorPositionChanged.connect(self._update_line_highlights)
        self._update_line_highlights()

        self.setMouseTracking(True)
        self.viewport().installEventFilter(self)
        self.gutter.setMouseTracking(True)  # To show the hand over markers.
        self.gutter.installEventFilter(self)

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
        self.gutter.update()

    def _marker_on(self, line: int) -> Optional[LineMarker]:
        """The marker on a line, counted from 1, as the text is now."""
        for marker, cursor in self._markers.values():
            if cursor.blockNumber() + 1 == line:
                return marker
        return None

    def marker_at(self, y: float) -> Optional[LineMarker]:
        """The marker beside the point in the margin, if any."""
        return self._marker_on(self.line_at(y))

    # Errors

    def show_errors(self, errors: list[VehicleUserError]) -> None:
        """Marks these errors, and no others."""
        self.highlighter.set_errors(errors)
        self._update_line_highlights()
        self.gutter.update()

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
        """Explains the error under the mouse, and handles the mouse in the margin."""
        if obj is self.gutter:
            return self._gutter_event(event) or super().eventFilter(obj, event)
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

    def paint_mark(self, painter: QPainter, line: int, rect: QRectF) -> None:
        if line in self._error_lines():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(ERROR_COLOUR)
            painter.drawEllipse(rect)
        elif (marker := self._marker_on(line)) is not None:
            paint_marker(painter, rect, marker.shape, marker.colour, marker.stale)

    def _gutter_event(self, event: QEvent) -> bool:
        """Lets markers in the margin be clicked, and explains them. Whether the event was handled."""
        if event.type() == QEvent.Type.MouseButtonPress:
            assert isinstance(event, QMouseEvent)
            marker = self.marker_at(event.position().y())
            if marker is not None and event.button() == Qt.MouseButton.LeftButton:
                self.marker_clicked.emit(marker.key)
                return True
        elif event.type() == QEvent.Type.MouseMove:
            assert isinstance(event, QMouseEvent)
            marker = self.marker_at(event.position().y())
            self.gutter.setCursor(
                Qt.CursorShape.PointingHandCursor if marker is not None else Qt.CursorShape.ArrowCursor
            )
        elif event.type() == QEvent.Type.ToolTip:
            assert isinstance(event, QHelpEvent)
            marker = self.marker_at(event.pos().y())
            if marker is not None:
                QToolTip.showText(event.globalPos(), marker.tooltip, self.gutter)
            else:
                QToolTip.hideText()
            return True
        return False
