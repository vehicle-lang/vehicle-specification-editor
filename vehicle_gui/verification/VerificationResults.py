from collections import Counter
from typing import Iterable, Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from vehicle_lang.common.compiler.list import PropertySummary
from vehicle_lang.verification import (
    MultiPropertyFinish,
    MultiPropertyStart,
    ProgressEvent,
    PropertyAddress,
    PropertyFinish,
    PropertyStart,
    QueryAddress,
    QueryError,
    QueryFinish,
    QuerySkipped,
    QueryStart,
    VerificationFinish,
    VerificationStart,
)

from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.verification.InputChange import InputChange
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status, combined_status
from vehicle_gui.verification.witness import witness_of


def scalar_address(name: str) -> PropertyAddress:
    """The address of a property without sub-properties, or of a group as a whole."""
    return PropertyAddress(name, ())


def display_name(address: PropertyAddress) -> str:
    """How an address is written, e.g. `robust[3]`; indices are stored innermost first."""
    return address.propertyName + "".join(f"[{index}]" for index in reversed(address.propertyIndices))


class VerificationResults(QObject):
    """
    What is known about each property of the open specification: whether it
    has been checked and, if so, what was found. Properties declared over
    tensors are groups of sub-properties, which are found out as they are
    verified if their number isn't known beforehand.

    Kept across runs, so that verifying one property leaves the others'
    results. Each result remembers the inputs it was found with, so that a
    result is known to be possibly out of date when the specification's text,
    or a network, dataset or parameter its property depends on, has changed
    since. Changes are announced at most about ten times a second, so
    that a group of hundreds of sub-properties doesn't flood the views.
    """

    changed = pyqtSignal()
    # Properties or sub-properties have been added or removed, not just updated.
    structure_changed = pyqtSignal()

    NOTIFY_INTERVAL = 100  # milliseconds

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._properties: list[PropertySummary] = []
        self._sub_properties: dict[str, list[PropertyAddress]] = {}
        self._results: dict[PropertyAddress, PropertyResult] = {}
        # For a group whose sub-properties aren't known yet: how far its run has got.
        self._group_status: dict[str, Status] = {}
        self._settings = VerifySettings()
        self._run_inputs: Optional[RunInputs] = None  # What the latest run verifies with.
        self._current_inputs: Optional[RunInputs] = None

        self._structure_dirty = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.NOTIFY_INTERVAL)
        self._timer.timeout.connect(self._notify)

    # The properties

    @property
    def properties(self) -> list[PropertySummary]:
        return self._properties

    def set_properties(self, properties: list[PropertySummary]) -> None:
        """
        The specification's properties, after it is opened or saved. Results
        for properties that are still there are kept.
        """
        names = {summary.name for summary in properties}
        self._properties = list(properties)
        # Sub-properties are known from the declaration if its size is, else as they are found.
        self._sub_properties = {
            summary.name: _known_sub_properties(summary) or self._sub_properties.get(summary.name, [])
            for summary in properties
            if _is_group(summary)
        }
        self._results = {
            address: result for address, result in self._results.items() if address.propertyName in names
        }
        self._group_status = {name: status for name, status in self._group_status.items() if name in names}
        self._schedule(structure=True)

    def clear(self) -> None:
        """Forgets everything, e.g. when another specification is opened."""
        self._properties = []
        self._sub_properties = {}
        self._results = {}
        self._group_status = {}
        self._schedule(structure=True)

    def reset(self) -> None:
        """Forgets every result, keeping the properties, as if none had been verified."""
        self._results = {}
        self._group_status = {}
        names = {summary.name: summary for summary in self._properties}
        self._sub_properties = {name: _known_sub_properties(names[name]) for name in self._sub_properties}
        self._schedule(structure=True)

    def summary(self, name: str) -> Optional[PropertySummary]:
        return next((summary for summary in self._properties if summary.name == name), None)

    def is_group(self, name: str) -> bool:
        return name in self._sub_properties

    def is_group_address(self, address: PropertyAddress) -> bool:
        return not address.propertyIndices and self.is_group(address.propertyName)

    def sub_properties(self, name: str) -> list[PropertyAddress]:
        """A group's sub-properties as far as they are known, in index order."""
        return self._sub_properties.get(name, [])

    # Results

    def result(self, address: PropertyAddress) -> PropertyResult:
        """The result for a property without sub-properties, or for a sub-property."""
        return self._results.get(address) or PropertyResult()

    def status(self, address: PropertyAddress) -> Status:
        if self.is_group_address(address):
            return self.group_status(address.propertyName)
        return self.result(address).status

    def group_status(self, name: str) -> Status:
        sub_properties = self.sub_properties(name)
        if not sub_properties:
            return self._group_status.get(name, Status.NOT_CHECKED)
        return combined_status(self.result(address).status for address in sub_properties)

    def group_counts(self, name: str) -> Counter[Status]:
        return Counter(self.result(address).status for address in self.sub_properties(name))

    def counts(self, finished_only: bool = False) -> Counter[Status]:
        """
        How many properties have each status, counting each sub-property, and
        counting a group whose sub-properties aren't known yet as one. With
        `finished_only`, those waiting or being checked count as not checked.
        """
        counts: Counter[Status] = Counter()
        for summary in self._properties:
            if not self.is_group(summary.name):
                counts[self.result(scalar_address(summary.name)).status] += 1
            elif self.sub_properties(summary.name):
                counts += self.group_counts(summary.name)
            else:
                counts[self.group_status(summary.name)] += 1
        if finished_only:
            for status in (Status.QUEUED, Status.VERIFYING):
                counts[Status.NOT_CHECKED] += counts.pop(status, 0)
        return counts

    def finished(self) -> dict[PropertyAddress, PropertyResult]:
        """The results of properties that have been checked, rather than waiting or being checked."""
        return {
            address: result
            for address, result in self._results.items()
            if result.status is not Status.NOT_CHECKED and not result.status.is_active
        }

    def restore(self, found: dict[PropertyAddress, PropertyResult]) -> None:
        """Puts back results found before, e.g. when a specification is opened again."""
        for address, result in found.items():
            if address.propertyIndices:
                self._result_for(address)  # Makes the sub-property known.
            self._results[address] = result
        self._schedule(structure=True)

    def has_results(self) -> bool:
        return any(result.status is not Status.NOT_CHECKED for result in self._results.values())

    # Whether results are out of date

    def set_current_inputs(self, inputs: RunInputs) -> None:
        """What a verification started now would use, e.g. after the specification is edited."""
        self._current_inputs = inputs
        self._schedule()

    def changes(self, name: Optional[str] = None) -> list[InputChange]:
        """
        What has changed since the named property's results were found, of
        what they depend on; or, without a name, since any result was. Empty
        if they are all up to date.
        """
        names = [name] if name is not None else [summary.name for summary in self._properties]
        changes: dict[InputChange, None] = {}  # In order, without repeats.
        for each in names:
            for address in self._addresses(each):
                changes.update(dict.fromkeys(self._changes_since(address)))
        return list(changes)

    def changes_at(self, address: PropertyAddress) -> list[InputChange]:
        """What has changed since the result at the address was found, of what it depends on; a group's, of any of its sub-properties."""
        if self.is_group_address(address):
            return self.changes(address.propertyName)
        return self._changes_since(address)

    def out_of_date(self) -> list[str]:
        """The properties with results that may be out of date, in declaration order."""
        return [summary.name for summary in self._properties if self.changes(summary.name)]

    def _addresses(self, name: str) -> list[PropertyAddress]:
        """The addresses that have results of their own: a group's sub-properties, or the property itself."""
        return self.sub_properties(name) if self.is_group(name) else [scalar_address(name)]

    def _changes_since(self, address: PropertyAddress) -> list[InputChange]:
        current = self._current_inputs
        result = self._results.get(address)
        if current is None or result is None or result.inputs is None or result.status is Status.NOT_CHECKED:
            return []
        summary = self.summary(address.propertyName)
        depends_on = summary.dependencies if summary is not None else None
        return current.changes_since(result.inputs, depends_on)

    @property
    def running(self) -> bool:
        return any(status.is_active for status in self.counts())

    # A run

    def mark_queued(self, names: Iterable[str], settings: VerifySettings, inputs: RunInputs) -> None:
        """Marks properties as waiting to be verified with the inputs, forgetting what was found before."""
        self._settings = settings
        self._run_inputs = inputs
        names = set(names)
        for summary in self._properties:
            if summary.name not in names:
                continue
            if self.is_group(summary.name):
                self._group_status[summary.name] = Status.QUEUED
                for address in self.sub_properties(summary.name):
                    self._results[address] = self._new_result(Status.QUEUED)
            else:
                self._results[scalar_address(summary.name)] = self._new_result(Status.QUEUED)
        self._schedule()

    def stop(self) -> None:
        """The run has ended: whatever it didn't get to is no longer waiting."""
        for result in self._results.values():
            if result.status.is_active:
                result.status = Status.NOT_CHECKED
                result.started = result.duration = None
        for name, status in self._group_status.items():
            if status.is_active:
                self._group_status[name] = Status.NOT_CHECKED
        self._schedule()

    def handle_event(self, event: ProgressEvent) -> None:
        match event:
            case MultiPropertyStart():
                self._group_status[event.property_name] = Status.VERIFYING
            case MultiPropertyFinish():
                self._group_status.pop(event.property_name, None)
            case PropertyStart():
                self._result_for(event.property_address).start(event.timestamp, event.total_queries)
            case PropertyFinish():
                result = self._result_for(event.property_address)
                result.witness = witness_of(event.result)
                # A property whose solver couldn't decide a query stays undecided.
                if result.status is not Status.UNDECIDED or not event.verified:
                    result.finish(Status.HOLDS if event.verified else Status.FAILS, event.timestamp)
            case QueryStart():
                address = event.query_address
                self._result_for(address.property).queries[address.queryID] = QueryRun(started=event.timestamp)
            case QuerySkipped():
                self._result_for(event.query_address.property).skipped.add(event.query_address.queryID)
            case QueryFinish():
                run = self._query_run(event.query_address, event.timestamp)
                run.satisfiable = event.satisfied
                run.assignment = event.assignment
                run.finish(event.timestamp)
            case QueryError():
                run = self._query_run(event.query_address, event.timestamp)
                run.failure = event.failure
                run.finish(event.timestamp)
                result = self._result_for(event.query_address.property)
                result.failure = event.failure
                result.finish(Status.UNDECIDED, event.timestamp)
            case VerificationStart() | VerificationFinish():
                return
        self._schedule()

    def _result_for(self, address: PropertyAddress) -> PropertyResult:
        name = address.propertyName
        if address.propertyIndices and address not in self._sub_properties.setdefault(name, []):
            self._sub_properties[name].append(address)
            self._sub_properties[name].sort(key=lambda known: tuple(reversed(known.propertyIndices)))
            self._schedule(structure=True)
        if address not in self._results:
            self._results[address] = self._new_result(Status.QUEUED)
        return self._results[address]

    def _query_run(self, address: QueryAddress, timestamp: float) -> QueryRun:
        return self._result_for(address.property).queries.setdefault(address.queryID, QueryRun(started=timestamp))

    def _new_result(self, status: Status) -> PropertyResult:
        solver = self._settings.solver.name if self._settings.solver is not None else "The solver"
        return PropertyResult(status=status, solver=solver, timeout=self._settings.timeout, inputs=self._run_inputs)

    # Notifying

    def _schedule(self, structure: bool = False) -> None:
        self._structure_dirty |= structure
        if not self._timer.isActive():
            self._timer.start()

    def flush(self) -> None:
        """Announces pending changes now rather than when the timer fires."""
        self._timer.stop()
        self._notify()

    def _notify(self) -> None:
        if self._structure_dirty:
            self._structure_dirty = False
            self.structure_changed.emit()
        self.changed.emit()


def _is_group(summary: PropertySummary) -> bool:
    """Whether a property is declared over a tensor, and so has sub-properties."""
    return summary.dimensions is None or len(summary.dimensions) > 0


def _known_sub_properties(summary: PropertySummary) -> list[PropertyAddress]:
    return summary.addresses() if summary.dimensions else []
