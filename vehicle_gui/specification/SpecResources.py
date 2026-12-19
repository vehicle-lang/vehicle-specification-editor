from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.project.ResourceChoices import ParameterValue, ResourceChoices
from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.renderers.RendererRegistry import RendererRegistry


class SpecResources(QObject):
    """
    The open specification's declarations that need something from the user
    (networks, datasets, parameters, and renderers for its types) and what
    the user has chosen for them. Choices are saved with the specification,
    so they come back when it is reopened.
    """

    changed = pyqtSignal()
    """The declarations, or the choices for them, changed."""

    def __init__(self, model: SpecificationModel, renderers: RendererRegistry, parent: QObject | None = None):
        super().__init__(parent)
        self._model = model
        self._project: Optional[SpecProject] = None
        self._summary: Optional[SpecificationSummary] = None
        self._choices = ResourceChoices()
        self._renderers = renderers

        model.signals.specification_path_changed.connect(self._on_path_changed)
        model.signals.summary_changed.connect(self._on_summary_changed)

    # The declarations

    @property
    def summary(self) -> Optional[SpecificationSummary]:
        """The specification's declarations, or None if it doesn't type-check."""
        return self._summary

    @property
    def folder(self) -> Optional[Path]:
        """The folder the specification is in, where its files are looked for first; None if it isn't saved."""
        path = self._model.get_specification_path()
        return path.parent if path is not None else None

    def renderers_for(self, type_text: str) -> list[str]:
        """The names of the renderers that can draw values of the type."""
        return self._renderers.names_for(type_text)

    def renderer_options(self, type_text: str) -> list[RendererOption]:
        """Every renderer, with why it can't draw values of the type if it can't."""
        return self._renderers.options_for(type_text)

    # The choices

    def choices(self) -> ResourceChoices:
        """A copy of everything chosen."""
        return ResourceChoices.from_json(self._choices.to_json())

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

    def set_network(self, name: str, path: Optional[Path]) -> None:
        """Chooses the network's file, or clears the choice if `path` is None."""
        _set_or_clear(self._choices.networks, name, path)
        self._save()

    def set_dataset(self, name: str, path: Optional[Path]) -> None:
        """Chooses the dataset's file, or clears the choice if `path` is None."""
        _set_or_clear(self._choices.datasets, name, path)
        self._save()

    def set_parameter(self, name: str, value: Optional[ParameterValue]) -> None:
        _set_or_clear(self._choices.parameters, name, value)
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
            properties=sorted(summary.properties, key=lambda p: p.provenance.lineno),
        )

    # Following the specification

    def _on_path_changed(self, _path: Optional[Path]) -> None:
        previous, self._project = self._project, self._model.get_project()
        if previous is None and self._project is not None and not self._choices.is_empty():
            # A new specification saved for the first time keeps what was chosen for it.
            self._save()
        else:
            self._choices = self._project.load_resource_choices() if self._project else ResourceChoices()
            self.changed.emit()

    def _on_summary_changed(self, summary: Optional[SpecificationSummary]) -> None:
        self._summary = summary
        self.changed.emit()

    def _save(self) -> None:
        if self._project is not None:
            self._project.save_resource_choices(self._choices)
        self.changed.emit()


def _set_or_clear(choices: dict, name: str, value) -> None:
    if value is None:
        choices.pop(name, None)
    else:
        choices[name] = value
