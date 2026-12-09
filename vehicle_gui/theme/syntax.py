"""How the editor colours each kind of semantic token the language server reports."""

from PyQt6.QtGui import QColor, QTextCharFormat

from vehicle_gui.theme.Colors import Colors

# Token types not listed here (variables, functions, operators...) are drawn in the text colour.
_COLOURS = {
    "type": Colors.CODE_TYPE,
    "keyword": Colors.CODE_KEYWORD,
    "decorator": Colors.CODE_KEYWORD,
    "comment": Colors.CODE_COMMENT,
    "number": Colors.CODE_NUMBER,
    "string": Colors.CODE_STRING,
}


def token_formats() -> dict[str, QTextCharFormat]:
    formats = {}
    for token_type, colour in _COLOURS.items():
        text_format = QTextCharFormat()
        text_format.setForeground(QColor(colour))
        formats[token_type] = text_format
    return formats
