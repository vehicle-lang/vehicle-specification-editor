"""
The cards on the Spec page for each kind of declaration that needs something
from the user. Each card is built for the declarations of one type-check, and
`refresh` shows the current choices for them.
"""

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QGridLayout, QLabel, QVBoxLayout, QWidget
from vehicle_lang.list import DatasetSummary, NetworkSummary, ParameterSummary, TypeSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.specification.FileField import FileField
from vehicle_gui.specification.ParameterField import ParameterField
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.theme.stylesheet import mono_font


class FilesCard(Card):
    """A file for each declaration of a kind that is read from a file: networks or datasets."""

    def __init__(
        self,
        title: str,
        declarations: list[NetworkSummary] | list[DatasetSummary],
        file_filter: str,
        chosen: Callable[[str], Optional[Path]],
        choose: Callable[[str, Path], None],
    ):
        super().__init__(title)
        self.body.setSpacing(_DECLARATION_SPACING)
        self._chosen = chosen
        self._fields: dict[str, FileField] = {}
        for declaration in declarations:
            field = FileField(f"Choose a file for {declaration.name}", file_filter)
            field.file_chosen.connect(lambda path, name=declaration.name: choose(name, path))
            self.body.addLayout(_declaration(declaration.name, declaration.typeText, field))
            self._fields[declaration.name] = field

    def refresh(self) -> None:
        for name, field in self._fields.items():
            field.show_file(self._chosen(name))


class ParametersCard(Card):
    def __init__(self, resources: SpecResources, parameters: list[ParameterSummary]):
        super().__init__("Parameters")
        self.body.setSpacing(_DECLARATION_SPACING)
        self._resources = resources
        self._fields: dict[str, ParameterField] = {}
        for parameter in parameters:
            field = ParameterField(parameter.typeText, parameter.inferable)
            field.value_changed.connect(lambda value, name=parameter.name: resources.set_parameter(name, value))
            self.body.addLayout(_declaration(parameter.name, parameter.typeText, field))
            self._fields[parameter.name] = field

    def refresh(self) -> None:
        for name, field in self._fields.items():
            if not field.hasFocus():  # Don't overwrite what is being typed.
                field.show_value(self._resources.parameter(name))


class RenderersCard(Card):
    """The renderer for each type, which draws its values in results."""

    def __init__(self, resources: SpecResources, types: list[TypeSummary]):
        super().__init__("Renderers", hint="How values are drawn in results")
        self.body.setSpacing(_DECLARATION_SPACING)
        self._resources = resources
        self._combos: dict[str, tuple[TypeSummary, QComboBox]] = {}
        for type_ in types:
            combo = QComboBox()
            combo.setCursor(Qt.CursorShape.PointingHandCursor)
            combo.addItems(resources.renderers_for(type_.typeText))
            combo.textActivated.connect(lambda text, name=type_.name: resources.set_renderer(name, text))
            self.body.addLayout(_declaration(type_.name, type_.typeText, combo))
            self._combos[type_.name] = (type_, combo)

    def refresh(self) -> None:
        for name, (type_, combo) in self._combos.items():
            combo.setCurrentText(self._resources.renderer(name, type_.typeText))


# The space between one declaration and the next.
_DECLARATION_SPACING = 14


class DeclarationHeading(QWidget):
    """
    A declaration's name and type, written as in the specification:
    `name : type`. If the type doesn't fit beside the name, it goes on the
    line below, broken before its arrows if it is still too long.
    """

    SPACING = 6
    INDENT = 16

    def __init__(self, name: str, type_text: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._parts = [part.strip() for part in type_text.split("->")]

        self._name = QLabel(name)
        self._name.setObjectName("DeclarationName")
        self._name.setFont(mono_font(12))
        self._colon = QLabel(":")
        self._colon.setObjectName("DeclarationColon")
        self._colon.setFont(mono_font(12))
        self._type = QLabel()
        self._type.setObjectName("DeclarationType")
        self._type.setFont(mono_font(12))
        self._type.setToolTip(type_text)
        # Lets the heading be narrower than the type on one line, so that it can be resized and rearranged.
        self._type.setMinimumWidth(1)

        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setHorizontalSpacing(self.SPACING)
        self._layout.setVerticalSpacing(2)
        self._layout.addWidget(self._name, 0, 0)
        self._layout.addWidget(self._colon, 0, 1)
        self._layout.setColumnStretch(3, 1)
        self._beside: Optional[bool] = None
        self._arrange()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrange()

    def _arrange(self) -> None:
        one_line = " → ".join(self._parts)
        metrics = self._type.fontMetrics()
        beside_width = (
            self._name.sizeHint().width() + self._colon.sizeHint().width() + 2 * self.SPACING
            + metrics.horizontalAdvance(one_line)
        )
        beside = self.width() == 0 or beside_width <= self.width()
        fits_below = metrics.horizontalAdvance(one_line) <= self.width() - self.INDENT
        self._type.setText(one_line if beside or fits_below else "\n→ ".join(self._parts))

        if beside != self._beside:
            self._beside = beside
            self._layout.removeWidget(self._type)
            if beside:
                self._type.setContentsMargins(0, 0, 0, 0)
                self._layout.addWidget(self._type, 0, 2)
            else:
                self._type.setContentsMargins(self.INDENT, 0, 0, 0)
                self._layout.addWidget(self._type, 1, 0, 1, 4)


def _declaration(name: str, type_text: str, field: QWidget) -> QVBoxLayout:
    """A declaration's heading, with the field for it underneath."""
    column = QVBoxLayout()
    column.setSpacing(8)
    column.addWidget(DeclarationHeading(name, type_text))
    column.addWidget(field)
    return column
