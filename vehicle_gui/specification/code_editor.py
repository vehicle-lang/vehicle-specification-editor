from collections import defaultdict

from PyQt6.QtCore import QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPainter, QPaintEvent, QTextCharFormat, QTextCursor, QTextFormat
from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget
from superqt.utils import CodeSyntaxHighlight
from vehicle_lang.error import VehicleUserError

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import mono_font

_ERROR_MARK = QColor("#D92D20")
_ERROR_LINE = QColor("#FEF3F2")
_CURRENT_LINE = QColor("#F7F8FA")


class ExtendedSyntaxHighlight(CodeSyntaxHighlight):
    """Syntax highlighter for Vehicle language with error highlighting"""
    def __init__(self, parent, lang, theme):
        self.line_errors = defaultdict(list[VehicleUserError])  # Map line numbers to lists of errors
        super().__init__(parent, lang, theme)

        # Squiggle format for errors
        self.error_format = QTextCharFormat()
        self.error_format.setUnderlineColor(_ERROR_MARK)
        self.error_format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)

    def set_errors(self, errors: list[VehicleUserError]):
        """Set the list of errors to highlight"""
        self.line_errors.clear()
        for err in errors:
            provenance = err.provenance
            if provenance:
                line = provenance.lineno
                self.line_errors[line].append(err)
        self.rehighlight()

    def highlightBlock(self, text):
        """Highlight the current block, adding error highlights if needed"""
        super().highlightBlock(text)
        if not text: return

        block_number = self.currentBlock().blockNumber() + 1

        for err in self.line_errors.get(block_number, []):
            prov = err.provenance
            if block_number == prov.lineno and block_number == prov.end_lineno:     
                # Single-line error
                start_idx = max(0, prov.col_offset - 1)
                end_idx = min(len(text) - 1, prov.end_col_offset - 2)
            elif block_number == prov.lineno:                                
                # First line of multi-line error
                start_idx = max(0, prov.col_offset - 1)
                end_idx = len(text) - 1
            elif block_number == prov.end_lineno:                                  
                # Last line of multi-line error
                start_idx = 0
                end_idx = min(len(text) - 1, prov.end_col_offset - 2)
            elif prov.lineno < block_number < prov.end_lineno:                      
                # Middle line of multi-line error
                start_idx = 0
                end_idx = len(text) - 1
            else:
                # No error on this line
                continue                                                    
                
            # Overlay error underline while preserving token foreground/background.
            length = max(0, end_idx - start_idx + 1)
            base_format = QTextCharFormat(self.format(start_idx))
            base_format.merge(self.error_format)
            self.setFormat(start_idx, length, base_format)

            
class CodeEditor(QPlainTextEdit):
    """
    The specification's text, syntax-highlighted, with line numbers. Errors
    are underlined, their lines tinted and marked in the margin, and
    explained when the mouse is over them.
    """

    def __init__(self, lang: str, theme: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodeEditor")
        self.setFont(mono_font(13))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setPlaceholderText("Write your Vehicle specification here…")

        self._gutter = _Gutter(self)
        self.highlighter = ExtendedSyntaxHighlight(self.document(), lang, theme)

        self.blockCountChanged.connect(lambda _count: self._update_gutter_width())
        self.updateRequest.connect(self._update_gutter)
        self.cursorPositionChanged.connect(self._update_line_highlights)
        self._update_gutter_width()
        self._update_line_highlights()

        self.setMouseTracking(True)
        self.viewport().installEventFilter(self)

    # Errors

    def add_errors(self, errors: list[VehicleUserError]) -> None:
        self.highlighter.set_errors(errors)
        self._update_line_highlights()
        self._gutter.update()

    def clear_errors(self) -> None:
        self.add_errors([])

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
        line_height = self.fontMetrics().height()
        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        while block.isValid() and top <= event.rect().bottom():
            bottom = top + self.blockBoundingRect(block).height()
            if block.isVisible() and bottom >= event.rect().top():
                line = block.blockNumber() + 1
                if line in error_lines:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(_ERROR_MARK)
                    painter.drawEllipse(QRectF(_Gutter.PADDING, top + (line_height - 8) / 2, 8, 8))
                painter.setPen(QColor(Colors.UNDECIDED))
                painter.drawText(
                    0, int(top), self._gutter.width() - _Gutter.PADDING, line_height,
                    Qt.AlignmentFlag.AlignRight, str(line),
                )
            block = block.next()
            top = bottom


class _Gutter(QWidget):
    """The margin left of the text: line numbers, and a mark on lines with errors."""

    PADDING = 8
    MARK_SPACE = 14
    TEXT_GAP = 10

    def __init__(self, editor: CodeEditor):
        super().__init__(editor)
        self._editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self._editor.gutter_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        self._editor.paint_gutter(event)
