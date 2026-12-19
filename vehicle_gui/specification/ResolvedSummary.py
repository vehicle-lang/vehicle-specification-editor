from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from vehicle_lang import VehicleError, VehicleUserError
from vehicle_lang.common.compiler.list import PropertySummary, SpecificationSummary, list_entities

from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecResources import SpecResources


class ResolvedSummary(QObject):
    """
    The specification's declarations as Vehicle sees them with the networks,
    datasets and parameters chosen: sizes that depend on them worked out,
    e.g. `robust : Vector Bool n` has `n` sub-properties, where `n` is the
    number of images in the dataset chosen, and what is wrong with any
    choice Vehicle can't use, e.g. a parameter value not of its type.

    Asks Vehicle again whenever the saved specification or the choices
    change; for a change of choice, once they have stopped changing for a
    moment.
    """

    changed = pyqtSignal()
    """The declarations, or what Vehicle makes of the choices, changed."""
    properties_changed = pyqtSignal(list)  # list[PropertySummary]

    DELAY = 300  # Milliseconds.

    def __init__(self, model: SpecificationModel, resources: SpecResources, parent: QObject | None = None):
        super().__init__(parent)
        self._model = model
        self._resources = resources
        self._summary: Optional[SpecificationSummary] = None
        self._asked: Optional[tuple] = None  # What Vehicle was last asked about.

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self._update)
        model.signals.summary_changed.connect(lambda _summary: self._update())
        resources.changed.connect(self._timer.start)

    @property
    def summary(self) -> Optional[SpecificationSummary]:
        """The declarations, or None if the specification doesn't type-check."""
        return self._summary

    @property
    def properties(self) -> list[PropertySummary]:
        return list(self._summary.properties) if self._summary is not None else []

    def problems(self, name: str) -> tuple[VehicleUserError, ...]:
        """What is wrong with what was chosen for the network, dataset or parameter, if anything."""
        summary = self._summary
        if summary is None:
            return ()
        for declaration in (*summary.networks, *summary.datasets, *summary.parameters):
            if declaration.name == name:
                return declaration.status.errors
        return ()

    def invalid(self) -> list[str]:
        """The names of the declarations whose choices Vehicle can't use."""
        summary = self._summary
        if summary is None:
            return []
        return [d.name for d in (*summary.networks, *summary.datasets, *summary.parameters) if d.status.errors]

    def _update(self) -> None:
        self._timer.stop()
        summary = self._model.summary
        path = self._model.get_specification_path()
        inputs = self._inputs(summary)
        question = (id(summary), path, inputs)
        if question == self._asked:
            return
        self._asked = question
        previous = self._summary
        self._summary = self._resolve(summary, path, inputs)
        if self._summary is not previous:
            self.changed.emit()
        if (previous.properties if previous else []) != self.properties:
            self.properties_changed.emit(self.properties)

    def _inputs(self, summary: Optional[SpecificationSummary]) -> tuple:
        """The choices for the specification's declarations."""
        if summary is None:
            return ((), (), ())
        choices = self._resources.choices()
        return tuple(
            tuple((d.name, chosen[d.name]) for d in declarations if d.name in chosen)
            for declarations, chosen in (
                (summary.networks, choices.networks),
                (summary.datasets, choices.datasets),
                (summary.parameters, choices.parameters),
            )
        )

    @staticmethod
    def _resolve(
        summary: Optional[SpecificationSummary], path: Optional[Path], inputs: tuple
    ) -> Optional[SpecificationSummary]:
        networks, datasets, parameters = inputs
        if summary is None or path is None or not (networks or datasets or parameters):
            return summary
        try:
            return list_entities(path, networks=dict(networks), datasets=dict(datasets), parameters=dict(parameters))
        except VehicleError:
            # E.g. the file has changed since it was saved; verifying will say what is wrong.
            return summary
