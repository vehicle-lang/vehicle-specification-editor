from dataclasses import dataclass
from PyQt6.QtCore import QObject, pyqtSignal

from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.VariableRenderer import VariableRenderer
from vehicle_gui.specification.SpecResources import SpecResources


@dataclass(frozen=True)
class VariableLook:
    """How one variable of a witness is drawn."""

    type_name: str
    """Its type as Vehicle names it: a type synonym, e.g. `Image`, or else the type, e.g. `Tensor Real [5]`."""
    type_text: str
    """Its type written out, e.g. "Tensor Real [28, 28]" for `Image`."""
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
        self.generation = 0
        """Goes up with each change, so a view can tell whether what it drew is still right."""
        resources.changed.connect(self._on_changed)

    def _on_changed(self) -> None:
        self.generation += 1
        self.changed.emit()

    def look(self, type_name: str) -> VariableLook:
        """How a variable is drawn, given its type as Vehicle names it, e.g. `Image` or `Tensor Real [5]`."""
        summary = self._resources.summary
        synonym = next((type_ for type_ in summary.types if type_.name == type_name), None) if summary else None
        type_text = synonym.typeText if synonym is not None else type_name
        return VariableLook(
            type_name=type_name,
            type_text=type_text,
            renderer=self._resources.renderer(type_name, type_text),
            options=self._resources.renderer_options(type_text),
        )

    def create_renderer(self, look: VariableLook) -> VariableRenderer:
        return self._registry.create(look.renderer)

    def choose_renderer(self, look: VariableLook, renderer: str) -> None:
        self._resources.set_renderer(look.type_name, renderer)
