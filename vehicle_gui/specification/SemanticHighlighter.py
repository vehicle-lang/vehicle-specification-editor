from collections import defaultdict

from PyQt6.QtGui import QColor, QSyntaxHighlighter, QTextBlockUserData, QTextCharFormat, QTextDocument
from vehicle_lang.error import VehicleUserError

from vehicle_gui.language_server.tokens import SemanticToken
from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.syntax import token_formats

ERROR_COLOUR = QColor(Colors.ERROR_MARKER)


class _LineTokens(QTextBlockUserData):
    """The tokens on one line, kept with its block so they move with it as lines are added above."""

    def __init__(self, tokens: list[SemanticToken]):
        super().__init__()
        self.tokens = tokens


class SemanticHighlighter(QSyntaxHighlighter):
    """
    Colours the specification as the language server says, and underlines
    its errors.

    The server answers for the text as it was when asked; until its next
    answer, lines keep the colours they had, and new lines are uncoloured.
    """

    def __init__(self, document: QTextDocument):
        super().__init__(document)
        self._formats = token_formats()
        self.line_errors: dict[int, list[VehicleUserError]] = defaultdict(list)  # By line, counted from 1.

        self._error_format = QTextCharFormat()
        self._error_format.setUnderlineColor(ERROR_COLOUR)
        self._error_format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)

    def set_tokens(self, tokens: list[SemanticToken]) -> None:
        by_line: dict[int, list[SemanticToken]] = defaultdict(list)
        for token in tokens:
            by_line[token.line].append(token)
        block = self.document().firstBlock()
        while block.isValid():
            block.setUserData(_LineTokens(by_line.get(block.blockNumber(), [])))
            block = block.next()
        self.rehighlight()

    def set_errors(self, errors: list[VehicleUserError]) -> None:
        self.line_errors.clear()
        for error in errors:
            if error.provenance is not None:
                self.line_errors[error.provenance.lineno].append(error)
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        self._colour_tokens()
        self._underline_errors(text)

    def _colour_tokens(self) -> None:
        data = self.currentBlockUserData()
        if not isinstance(data, _LineTokens):
            return
        # Where tokens overlap, the server means the first to win; later formats override earlier ones.
        for token in reversed(data.tokens):
            text_format = self._formats.get(token.type)
            if text_format is not None:
                self.setFormat(token.start, token.length, text_format)

    def _underline_errors(self, text: str) -> None:
        if not text:
            return
        line = self.currentBlock().blockNumber() + 1
        for error in self.line_errors.get(line, []):
            provenance = error.provenance
            # Columns count from 1, and the end column is just past the error.
            start = provenance.col_offset - 1 if line == provenance.lineno else 0
            end = provenance.end_col_offset - 1 if line == provenance.end_lineno else len(text)
            start, end = max(0, start), min(len(text), end)
            for position in range(start, end):
                # Keeps each character's colour.
                char_format = QTextCharFormat(self.format(position))
                char_format.merge(self._error_format)
                self.setFormat(position, 1, char_format)
