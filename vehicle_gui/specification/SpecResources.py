from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.project.ResourceChoices import ParameterValue, ResourceChoices
from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel
from vehicle_gui.specification.SpecificationModel import SpecificationModel, TypingResult
from vehicle_gui.VariableRenders import VariableRenderer, load_renderer_classes


class SpecResources(QObject):
    """
    The open specification's declarations that need something from the user
    (networks, datasets, parameters, and renderers for its types) and what
    the user has chosen for them. Choices are saved with the specification,
    so they come back when it is reopened.
    """

    changed = pyqtSignal()
    """The declarations, or the choices for them, changed."""

    def __init__(self, model: SpecificationModel, parent: QObject | None = None):
        super().__init__(parent)
        self._model = model
        self._project: Optional[SpecProject] = None
        self._summary: Optional[SpecificationSummary] = None
        self._choices = ResourceChoices()
        self._renderers = {renderer.name(): renderer for renderer in load_renderer_classes()}

        model.signals.specification_path_changed.connect(self._on_path_changed)
        model.signals.specification_typing_result_changed.connect(self._on_typing_result_changed)

    # The declarations

    @property
    def summary(self) -> Optional[SpecificationSummary]:
        """The specification's declarations, or None if it doesn't type-check."""
        return self._summary

    def renderers_for(self, type_text: str) -> list[str]:
        """The names of the renderers that can draw values of the type."""
        return [name for name, renderer in self._renderers.items() if renderer.supports_variable_type(type_text) is None]

    # The choices

    def network(self, name: str) -> Optional[Path]:
        return self._choices.networks.get(name)

    def dataset(self, name: str) -> Optional[Path]:
        return self._choices.datasets.get(name)

    def parameter(self, name: str) -> Optional[ParameterValue]:
        return self._choices.parameters.get(name)

    def renderer(self, type_name: str, type_text: str) -> str:
        """The renderer chosen for the type, or else the first that can draw it."""
        chosen = self._choices.renderers.get(type_name)
        available = self.renderers_for(type_text)
        if chosen in available or not available:
            return chosen or ""
        return available[0]

    def set_network(self, name: str, path: Path) -> None:
        self._choices.networks[name] = path
        self._save()

    def set_dataset(self, name: str, path: Path) -> None:
        self._choices.datasets[name] = path
        self._save()

    def set_parameter(self, name: str, value: Optional[ParameterValue]) -> None:
        if value is None:
            self._choices.parameters.pop(name, None)
        else:
            self._choices.parameters[name] = value
        self._save()

    def set_renderer(self, type_name: str, renderer: str) -> None:
        self._choices.renderers[type_name] = renderer
        self._save()

    # Readiness

    def missing(self) -> list[str]:
        """The names of the declarations that still need something from the user."""
        if self._summary is None:
            return []
        return (
            [n.name for n in self._summary.networks if self.network(n.name) is None]
            + [d.name for d in self._summary.datasets if self.dataset(d.name) is None]
            + [p.name for p in self._summary.parameters if not p.inferable and self.parameter(p.name) is None]
        )

    def snapshot(self) -> ResourceInputsModel:
        """The choices for the current declarations, to verify with."""
        summary = self._summary
        assert summary is not None, "The specification doesn't type-check."
        return ResourceInputsModel(
            networks={n.name: self.network(n.name) for n in summary.networks if self.network(n.name)},
            datasets={d.name: self.dataset(d.name) for d in summary.datasets if self.dataset(d.name)},
            parameters={
                p.name: self.parameter(p.name) for p in summary.parameters if self.parameter(p.name) is not None
            },
            types=self._renderer_classes(summary),
            properties=sorted(summary.properties, key=lambda p: p.provenance.lineno),
        )

    def _renderer_classes(self, summary: SpecificationSummary) -> dict[str, type[VariableRenderer]]:
        result = {}
        for type_ in summary.types:
            name = self.renderer(type_.name, type_.typeText)
            if name in self._renderers:
                result[type_.name] = self._renderers[name]
        return result

    # Following the specification

    def _on_path_changed(self, _path: Optional[Path]) -> None:
        previous, self._project = self._project, self._model.get_project()
        if previous is None and self._project is not None and not self._choices.is_empty():
            # A new specification saved for the first time keeps what was chosen for it.
            self._save()
        else:
            self._choices = self._project.load_resource_choices() if self._project else ResourceChoices()
            self.changed.emit()

    def _on_typing_result_changed(self, result: TypingResult) -> None:
        self._summary = result if isinstance(result, SpecificationSummary) else None
        self.changed.emit()

    def _save(self) -> None:
        if self._project is not None:
            self._project.save_resource_choices(self._choices)
        self.changed.emit()
