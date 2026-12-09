from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from vehicle_lang.error import VehicleError
from vehicle_lang.list import PropertySummary, SpecificationSummary

from vehicle_gui.specification.listing import list_with_resources
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecResources import SpecResources


class ResolvedProperties(QObject):
    """
    The specification's properties, with sizes that depend on its resources
    worked out from the ones chosen: e.g. `robust : Vector Bool n` has `n`
    sub-properties, where `n` is the number of images in the dataset chosen.
    Without the choices, or if Vehicle can't use them, sizes are as declared.

    Asks Vehicle again whenever the saved specification or the networks,
    datasets or parameters chosen change; for a change of choice, once they
    have stopped changing for a moment, e.g. while a parameter is typed.
    """

    changed = pyqtSignal(list)  # list[PropertySummary]

    DELAY = 300  # Milliseconds.

    def __init__(self, model: SpecificationModel, resources: SpecResources, parent: QObject | None = None):
        super().__init__(parent)
        self._model = model
        self._resources = resources
        self._properties: list[PropertySummary] = []
        self._asked: Optional[tuple] = None  # What Vehicle was last asked about.

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self._update)
        model.signals.summary_changed.connect(lambda _summary: self._update())
        resources.changed.connect(self._timer.start)

    @property
    def properties(self) -> list[PropertySummary]:
        return self._properties

    def _update(self) -> None:
        self._timer.stop()
        summary = self._model.summary
        path = self._model.get_specification_path()
        inputs = self._inputs(summary)
        question = (id(summary), path, inputs)
        if question == self._asked:
            return
        self._asked = question
        properties = self._resolve(summary, path, inputs)
        if properties != self._properties:
            self._properties = properties
            self.changed.emit(properties)

    def _inputs(self, summary: Optional[SpecificationSummary]) -> tuple:
        """The choices for the specification's declarations that Vehicle can use: files that exist, and values."""
        if summary is None:
            return ((), (), ())
        resources = self._resources
        networks = tuple((n.name, resources.network(n.name)) for n in summary.networks if _exists(resources.network(n.name)))
        datasets = tuple((d.name, resources.dataset(d.name)) for d in summary.datasets if _exists(resources.dataset(d.name)))
        parameters = tuple(
            (p.name, resources.parameter(p.name)) for p in summary.parameters if resources.parameter(p.name) is not None
        )
        return networks, datasets, parameters

    @staticmethod
    def _resolve(summary: Optional[SpecificationSummary], path: Optional[Path], inputs: tuple) -> list[PropertySummary]:
        if summary is None:
            return []
        networks, datasets, parameters = inputs
        if path is None or not (networks or datasets or parameters):
            return list(summary.properties)
        try:
            return list_with_resources(path, dict(networks), dict(datasets), dict(parameters)).properties
        except VehicleError:
            # E.g. a dataset Vehicle can't read; verifying will say so.
            return list(summary.properties)


def _exists(path: Optional[Path]) -> bool:
    return path is not None and path.is_file()
