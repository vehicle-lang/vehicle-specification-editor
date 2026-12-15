from PyQt6.QtWidgets import QVBoxLayout, QWidget

from vehicle_gui.components.DeclarationHeading import DeclarationHeading
from vehicle_gui.theme.stylesheet import CODE_FONT_SIZE

DECLARATION_SPACING = 14
"""The space between one declaration's field and the next."""


def declaration_field(name: str, type_text: str, field: QWidget) -> QVBoxLayout:
    """A declaration's heading, with the field for it underneath, as on the Spec page's cards."""
    column = QVBoxLayout()
    column.setSpacing(8)
    column.addWidget(DeclarationHeading(name, type_text, spread=True, font_size=CODE_FONT_SIZE))
    column.addWidget(field)
    return column
