from dataclasses import dataclass
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.VariableRenderer import VariableRenderer
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.verification.witness_types import WitnessTypes


@dataclass(frozen=True)
class VariableLook:
    """How one variable of a witness is drawn."""

    type_name: Optional[str]
    """The type synonym it is declared with, if it could be told."""
    type_text: str
    """Its type as written, e.g. "Tensor Real [5]"."""
    renderer: str
    options: list[RendererOption]
    """Every renderer, with why it can't draw it if it can't; choosing one sets it for the type everywhere."""


class WitnessRendering(QObject):
    """
    Decides how the variables of a witness are drawn: with the renderer
    chosen on the Spec page for the variable's type.
    """

    changed = pyqtSignal()
    """A renderer choice, or the specification's types, changed: witnesses should be drawn again."""

    def __init__(self, resources: SpecResources, registry: RendererRegistry, parent: QObject | None = None):
        super().__init__(parent)
        self._resources = resources
        self._registry = registry
        self._types = WitnessTypes()
        self.generation = 0
        """Goes up with each change, so a view can tell whether what it drew is still right."""
        resources.changed.connect(self._on_changed)

    def show_specification(self, text: str, summary: Optional[SpecificationSummary]) -> None:
        self._types = WitnessTypes(text, summary)
        self._on_changed()

    def _on_changed(self) -> None:
        self.generation += 1
        self.changed.emit()

    def look(self, property_name: str, variable: str, shape: tuple[int, ...]) -> VariableLook:
        type_ = self._types.type_of(property_name, variable, shape)
        if type_ is None:
            type_text = _shape_text(shape)
            return VariableLook(None, type_text, "Text", [RendererOption("Text")])
        return VariableLook(
            type_name=type_.name,
            type_text=type_.typeText,
            renderer=self._resources.renderer(type_.name, type_.typeText),
            options=self._resources.renderer_options(type_.typeText),
        )

    def create_renderer(self, look: VariableLook) -> VariableRenderer:
        return self._registry.create(look.renderer)

    def choose_renderer(self, look: VariableLook, renderer: str) -> None:
        if look.type_name is not None:
            self._resources.set_renderer(look.type_name, renderer)


def _shape_text(shape: tuple[int, ...]) -> str:
    return "Real" if not shape else f"Tensor Real [{', '.join(str(size) for size in shape)}]"
