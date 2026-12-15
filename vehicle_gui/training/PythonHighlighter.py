import keyword
import re

from PyQt6.QtGui import QSyntaxHighlighter, QTextDocument

from vehicle_gui.theme.syntax import token_formats

# In order: a later rule colours over an earlier one, e.g. a keyword inside a string is a string.
_RULES = [
    ("keyword", re.compile(r"\b(?:" + "|".join(keyword.kwlist) + r")\b")),
    ("number", re.compile(r"\b\d+(?:\.\d*)?(?:e[+-]?\d+)?\b")),
    ("string", re.compile(r"\"[^\"\\]*(?:\\.[^\"\\]*)*\"|'[^'\\]*(?:\\.[^'\\]*)*'")),
    ("comment", re.compile(r"#.*$")),
]


class PythonHighlighter(QSyntaxHighlighter):
    """
    Colours Python's keywords, numbers, strings and comments as the editor
    colours Vehicle's. Line by line, which is enough for generated code,
    which has no strings that span lines.
    """

    def __init__(self, document: QTextDocument):
        super().__init__(document)
        self._formats = token_formats()

    def highlightBlock(self, text: str) -> None:
        for kind, pattern in _RULES:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), self._formats[kind])
