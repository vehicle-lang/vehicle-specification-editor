"""
The cards on the Spec page for each kind of declaration that needs something
from the user. Each card is built for the declarations of one type-check, and
`refresh` shows the current choices for them.
"""

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget
from vehicle_lang.list import DatasetSummary, NetworkSummary, ParameterSummary, PropertySummary, TypeSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.components.DeclarationHeading import DeclarationHeading
from vehicle_gui.specification.FileField import FileField
from vehicle_gui.specification.ParameterField import ParameterField
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.theme.stylesheet import link


class FilesCard(Card):
    """A file for each declaration of a kind that is read from a file: networks or datasets."""

    def __init__(
        self,
        title: str,
        declarations: list[NetworkSummary] | list[DatasetSummary],
        file_filter: str,
        chosen: Callable[[str], Optional[Path]],
        choose: Callable[[str, Optional[Path]], None],
    ):
        super().__init__(title)
        self.body.setSpacing(_DECLARATION_SPACING)
        self._chosen = chosen
        self._fields: dict[str, FileField] = {}
        for declaration in declarations:
            field = FileField(f"Choose a file for {declaration.name}", file_filter)
            field.file_chosen.connect(lambda path, name=declaration.name: choose(name, path))
            field.cleared.connect(lambda name=declaration.name: choose(name, None))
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
            field = ParameterField(parameter.typeText, required=not parameter.inferable)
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


class PropertiesCard(Card):
    """The properties declared, each with a link to its declaration in the editor."""

    SHOWN = 8  # Shown at first; the rest after "Show all".

    def __init__(self, properties: list[PropertySummary], show_line: Callable[[int], None]):
        super().__init__("Properties", hint=f"{len(properties)} declared")
        self.body.setSpacing(_DECLARATION_SPACING)
        self._rows: list[QWidget] = []
        for summary in sorted(properties, key=lambda summary: summary.provenance.lineno):
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(8)
            layout.addWidget(DeclarationHeading(summary.name, summary.typeText), 1)
            line = summary.provenance.lineno
            show = QLabel(link(str(line), f"Line {line} ↗"))
            show.setObjectName("ShowInEditor")
            show.setToolTip("Show in the editor")
            show.linkActivated.connect(lambda href: show_line(int(href)))
            layout.addWidget(show, alignment=Qt.AlignmentFlag.AlignTop)
            self.body.addWidget(row)
            self._rows.append(row)
        self._more = QLabel(link("all", f"Show all {len(properties)}"))
        self._more.linkActivated.connect(lambda _href: self._show_all())
        self.body.addWidget(self._more)
        self._collapse()

    def refresh(self) -> None:
        pass

    def _collapse(self) -> None:
        for position, row in enumerate(self._rows):
            row.setVisible(position < self.SHOWN)
        self._more.setVisible(len(self._rows) > self.SHOWN)

    def _show_all(self) -> None:
        for row in self._rows:
            row.show()
        self._more.hide()


# The space between one declaration and the next.
_DECLARATION_SPACING = 14


def _declaration(name: str, type_text: str, field: QWidget) -> QVBoxLayout:
    """A declaration's heading, with the field for it underneath."""
    column = QVBoxLayout()
    column.setSpacing(8)
    column.addWidget(DeclarationHeading(name, type_text))
    column.addWidget(field)
    return column
