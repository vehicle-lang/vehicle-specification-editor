from collections import defaultdict
from typing import Optional

from pygments.lexer import Lexer
from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, String, _TokenType
from PyQt6.QtGui import QSyntaxHighlighter, QTextDocument

from vehicle_gui.theme.syntax import token_formats

# In order: the first that a token is a kind of decides its colour. Others are drawn in the text colour.
_KINDS = [
    (Comment.Preproc, "decorator"),  # E.g. Agda's {-# OPTIONS ... #-}.
    (Comment, "comment"),
    (Keyword.Type, "type"),
    (Name.Builtin.Type, "type"),
    (Keyword, "keyword"),
    (String, "string"),
    (Number, "number"),
]


class LexerHighlighter(QSyntaxHighlighter):
    """
    Colours code in any language Pygments has a lexer for, e.g. "python" or
    "agda", as the editor colours Vehicle's, so that no tool for the
    language is needed.

    Lexes the whole document at once, as a token, e.g. a block comment, may
    span lines, so it suits text that is set rather than typed.
    """

    def __init__(self, document: QTextDocument, language: Optional[str] = None):
        super().__init__(document.parent())
        self._formats = token_formats()
        self._lexer: Optional[Lexer] = None
        self._spans: Optional[dict[int, list[tuple[int, int, str]]]] = None  # By line: start, length and kind.
        # Connected before the document is set, so that the tokens are forgotten before Qt colours the changed lines.
        document.contentsChange.connect(self._forget)
        self.setDocument(document)
        self.set_language(language)

    def set_language(self, language: Optional[str]) -> None:
        """The Pygments name of the language to colour, or None to colour nothing."""
        # Not stripping newlines, which would move every token up a line.
        self._lexer = get_lexer_by_name(language, stripnl=False) if language is not None else None
        self._forget()
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        if self._lexer is None:
            return
        spans = self._spans if self._spans is not None else self._lex()
        for start, length, kind in spans.get(self.currentBlock().blockNumber(), ()):
            self.setFormat(start, length, self._formats[kind])

    def _forget(self, *_change: int) -> None:
        self._spans = None

    def _lex(self) -> dict[int, list[tuple[int, int, str]]]:
        assert self._lexer is not None
        spans: dict[int, list[tuple[int, int, str]]] = defaultdict(list)
        line = column = 0
        for token, value in self._lexer.get_tokens(self.document().toPlainText()):
            kind = _kind(token)
            for index, part in enumerate(value.split("\n")):
                if index > 0:
                    line, column = line + 1, 0
                if kind is not None and part:
                    spans[line].append((column, len(part), kind))
                column += len(part)
        self._spans = spans
        return spans


def _kind(token: _TokenType) -> Optional[str]:
    return next((kind for parent, kind in _KINDS if token in parent), None)
