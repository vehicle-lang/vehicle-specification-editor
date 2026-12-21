from typing import Optional

from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from vehicle_gui.components.NumberedTextEdit import NumberedTextEdit
from vehicle_gui.generated.LexerHighlighter import LexerHighlighter
from vehicle_gui.theme.stylesheet import CODE_FONT_SIZE, mono_font


class CodeView(NumberedTextEdit):
    """Source, coloured and with its lines numbered, to read and copy but not to edit."""

    def __init__(self, language: Optional[str] = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodeEditor")  # Looks like the specification's editor.
        self.setReadOnly(True)
        self.setFont(mono_font(CODE_FONT_SIZE))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._highlighter = LexerHighlighter(self.document(), language)

    def set_language(self, language: Optional[str]) -> None:
        """The Pygments name of the language to colour the source as, or None to leave it plain."""
        self._highlighter.set_language(language)

    def show_source(self, source: str) -> None:
        """Shows the source, staying where it was scrolled to, e.g. after the specification is saved again."""
        scroll = self.verticalScrollBar().value()
        self.setPlainText(source)
        self.verticalScrollBar().setValue(scroll)
