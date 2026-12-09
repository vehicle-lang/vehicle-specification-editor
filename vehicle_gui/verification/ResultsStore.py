import json
from collections import Counter
from typing import Optional

from PyQt6.QtCore import QObject, QTimer

from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.verification.result_codec import result_from_json, result_to_json
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults

_VERSION = 1


class ResultsStore(QObject):
    """
    Keeps the open specification's results in its project, so that they come
    back when it is opened again. Saved a moment after they change, so that
    a run's results survive the application closing, or crashing, during it.
    """

    DELAY = 1000  # milliseconds

    def __init__(self, results: VerificationResults, parent: QObject | None = None):
        super().__init__(parent)
        self._results = results
        self._project: Optional[SpecProject] = None
        self._written: Optional[str] = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self.save)
        results.changed.connect(self._timer.start)

    def open(self, project: Optional[SpecProject]) -> None:
        """
        Saves the results of the specification that was open, and puts back
        the last results of the one being opened, if it has been saved.
        """
        self.save()
        self._project = None
        self._results.clear()
        self._project = project
        if project is None:
            return
        data = project.load_results()
        self._results.restore(_decoded(data))
        self._written = json.dumps(data, sort_keys=True) if data else None

    def save(self) -> None:
        self._timer.stop()
        # Until the specification's properties are known, e.g. while it is being
        # opened, the results can't be counted, and what was saved stays.
        if self._project is None or not self._results.properties:
            return
        data = self._encoded()
        text = json.dumps(data, sort_keys=True)
        if text != self._written:
            self._project.save_results(data)
            self._written = text

    def _encoded(self) -> dict:
        finished = self._results.finished()
        # What a run didn't finish isn't kept.
        counts = self._results.counts(finished_only=True)
        return {
            "version": _VERSION,
            "counts": {status.name: count for status, count in counts.items() if count},
            "results": [result_to_json(address, result) for address, result in finished.items()],
        }


def last_counts(project: SpecProject) -> Optional[Counter[Status]]:
    """How many properties had each status when the specification's results were last saved; None if never."""
    counts = project.load_results().get("counts")
    if not isinstance(counts, dict):
        return None
    try:
        return Counter({Status[name]: int(count) for name, count in counts.items()})
    except (KeyError, ValueError, TypeError):
        return None


def _decoded(data: dict) -> dict:
    if data.get("version") != _VERSION:
        return {}
    found = {}
    for entry in data.get("results", []):
        try:
            address, result = result_from_json(entry)
        except (KeyError, ValueError, TypeError):
            continue  # One unreadable result doesn't lose the others.
        found[address] = result
    return found
