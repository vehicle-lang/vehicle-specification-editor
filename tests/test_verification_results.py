import os
from pathlib import Path

import pytest
from vehicle_lang.common.compiler._haskell.provenance import Provenance
from vehicle_lang.common.compiler.list import PropertySummary
from vehicle_lang.verification import (
    Falsified,
    MultiPropertyStart,
    PropertyAddress,
    PropertyFinish,
    PropertyStart,
    QueryAddress,
    QueryError,
    QueryFinish,
    QuerySkipped,
    QueryStart,
    SolverTimedOut,
    Verified,
)

from vehicle_gui.project.ResourceChoices import ResourceChoices
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.verification.InputChange import InputChange, joined
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status, combined_status
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name, scalar_address

_HERE = Provenance(1, 1, 1, 2)
SETTINGS = VerifySettings(solver=Path("/usr/bin/Marabou"), timeout=120)
INPUTS = RunInputs.of("@property p : Bool", ResourceChoices())


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


def _property(name: str, dimensions: list[int] | None = [], dependencies: list[str] = []) -> PropertySummary:
    return PropertySummary(provenance=_HERE, name=name, typeText="Bool", dimensions=dimensions, dependencies=dependencies)


def _results(*properties: PropertySummary) -> VerificationResults:
    results = VerificationResults()
    results.set_properties(list(properties))
    return results


def test_a_group_fails_if_any_sub_property_fails() -> None:
    assert combined_status([Status.HOLDS, Status.FAILS, Status.VERIFYING]) is Status.FAILS
    assert combined_status([Status.HOLDS, Status.QUEUED]) is Status.QUEUED
    assert combined_status([Status.HOLDS, Status.UNDECIDED]) is Status.UNDECIDED
    assert combined_status([Status.HOLDS, Status.HOLDS]) is Status.HOLDS


def test_times_and_progress_come_from_vehicles_events() -> None:
    results = _results(_property("p"))
    p = scalar_address("p")
    results.mark_queued(["p"], SETTINGS, INPUTS)
    results.handle_event(PropertyStart(p, 3, timestamp=100.0))
    results.handle_event(QueryStart(QueryAddress(1, p), timestamp=100.5))
    results.handle_event(QueryFinish(QueryAddress(1, p), False, timestamp=102.0))
    result = results.result(p)
    assert (result.total_queries, result.queries_done()) == (3, 1)
    results.handle_event(QuerySkipped(QueryAddress(2, p), timestamp=102.0))
    results.handle_event(QuerySkipped(QueryAddress(3, p), timestamp=102.0))
    assert result.queries_done() == 3
    results.handle_event(PropertyFinish(p, result=Verified(()), timestamp=102.5))
    assert result.queries[1].duration == 1.5
    assert result.duration == 2.5


def test_a_run_takes_properties_from_waiting_to_decided() -> None:
    results = _results(_property("p1"), _property("p2"))
    p1, p2 = scalar_address("p1"), scalar_address("p2")
    results.mark_queued(["p1", "p2"], SETTINGS, INPUTS)
    assert results.status(p1) is Status.QUEUED and results.running

    results.handle_event(PropertyStart(p1, 1))
    assert results.status(p1) is Status.VERIFYING
    results.handle_event(PropertyFinish(p1, result=Verified(())))
    results.handle_event(PropertyStart(p2, 1))
    results.handle_event(PropertyFinish(p2, result=Falsified(())))

    assert results.status(p1) is Status.HOLDS
    assert results.status(p2) is Status.FAILS
    assert results.result(p1).solver == "Marabou"
    assert results.result(p1).duration is not None
    assert results.counts() == {Status.HOLDS: 1, Status.FAILS: 1}
    assert not results.running


def test_a_timeout_leaves_the_property_undecided() -> None:
    results = _results(_property("p"))
    address = scalar_address("p")
    results.mark_queued(["p"], SETTINGS, INPUTS)
    results.handle_event(PropertyStart(address, 1))
    results.handle_event(QueryError(QueryAddress(1, address), SolverTimedOut(command=("marabou",))))
    results.handle_event(PropertyFinish(address, result=Verified(())))
    assert results.status(address) is Status.UNDECIDED
    assert isinstance(results.result(address).failure, SolverTimedOut)


def test_sub_properties_are_found_as_they_are_verified() -> None:
    results = _results(_property("robust", dimensions=None))
    assert results.is_group("robust") and results.sub_properties("robust") == []
    results.mark_queued(["robust"], SETTINGS, INPUTS)
    assert results.counts() == {Status.QUEUED: 1}

    results.handle_event(MultiPropertyStart("robust"))
    for index, verified in [(1, False), (0, True)]:
        address = PropertyAddress("robust", (index,))
        results.handle_event(PropertyStart(address, 1))
        results.handle_event(PropertyFinish(address, result=Verified(()) if verified else Falsified(())))

    assert [display_name(a) for a in results.sub_properties("robust")] == ["robust[0]", "robust[1]"]
    assert results.group_status("robust") is Status.FAILS
    assert results.counts() == {Status.HOLDS: 1, Status.FAILS: 1}


def test_known_dimensions_give_sub_properties_before_a_run() -> None:
    results = _results(_property("matrix", dimensions=[2, 3]))
    names = [display_name(address) for address in results.sub_properties("matrix")]
    assert names[:4] == ["matrix[0][0]", "matrix[0][1]", "matrix[0][2]", "matrix[1][0]"]
    assert results.counts() == {Status.NOT_CHECKED: 6}


def test_stopping_a_run_unmarks_what_it_did_not_reach() -> None:
    results = _results(_property("p1"), _property("p2"))
    results.mark_queued(["p1", "p2"], SETTINGS, INPUTS)
    results.handle_event(PropertyStart(scalar_address("p1"), 1))
    results.handle_event(PropertyFinish(scalar_address("p1"), result=Verified(())))
    results.stop()
    assert results.counts() == {Status.HOLDS: 1, Status.NOT_CHECKED: 1}


def test_results_are_kept_for_one_property_when_another_is_verified() -> None:
    results = _results(_property("p1"), _property("p2"))
    results.mark_queued(["p1"], SETTINGS, INPUTS)
    results.handle_event(PropertyFinish(scalar_address("p1"), result=Falsified(())))
    results.mark_queued(["p2"], SETTINGS, INPUTS)
    assert results.status(scalar_address("p1")) is Status.FAILS


def test_results_become_out_of_date_when_what_they_were_found_with_changes() -> None:
    results = _results(_property("p1", dependencies=["eps"]), _property("p2"))
    results.set_current_inputs(INPUTS)
    results.mark_queued(["p1"], SETTINGS, INPUTS)
    results.handle_event(PropertyFinish(scalar_address("p1"), result=Verified(())))
    assert results.changes() == []

    edited = RunInputs.of("@property p : Bool -- edited", ResourceChoices(parameters={"eps": "0.1"}))
    results.set_current_inputs(edited)
    assert results.changes() == [InputChange("specification"), InputChange("parameter", "eps")]
    assert results.status(scalar_address("p1")) is Status.HOLDS

    # Undoing the edit brings them back up to date.
    results.set_current_inputs(INPUTS)
    assert results.changes() == []

    results.set_current_inputs(edited)
    results.mark_queued(["p1"], SETTINGS, edited)
    results.handle_event(PropertyFinish(scalar_address("p1"), result=Verified(())))
    assert results.changes() == []


def test_only_results_that_depend_on_a_changed_resource_become_out_of_date() -> None:
    text = "@property p : Bool"
    before = ResourceChoices(parameters={"eps": "0.1", "n": "3"})
    results = _results(
        _property("uses_eps", dependencies=["eps"]),
        _property("uses_n", dimensions=[2], dependencies=["n"]),
        _property("uses_nothing"),
    )
    results.set_current_inputs(RunInputs.of(text, before))
    results.mark_queued(["uses_eps", "uses_n", "uses_nothing"], SETTINGS, RunInputs.of(text, before))
    for address in (scalar_address("uses_eps"), PropertyAddress("uses_n", (0,)), PropertyAddress("uses_n", (1,)),
                    scalar_address("uses_nothing")):
        results.handle_event(PropertyFinish(address, result=Verified(())))

    results.set_current_inputs(RunInputs.of(text, ResourceChoices(parameters={"eps": "0.2", "n": "3"})))
    assert results.out_of_date() == ["uses_eps"]
    assert results.changes("uses_eps") == [InputChange("parameter", "eps")]
    assert results.changes("uses_n") == [] and results.changes("uses_nothing") == []

    # A group is out of date if its sub-properties are.
    results.set_current_inputs(RunInputs.of(text, ResourceChoices(parameters={"eps": "0.1", "n": "4"})))
    assert results.out_of_date() == ["uses_n"]

    # Any edit to the text may change any property.
    results.set_current_inputs(RunInputs.of(text + " -- edited", before))
    assert results.out_of_date() == ["uses_eps", "uses_n", "uses_nothing"]


def test_the_property_list_marks_out_of_date_rows() -> None:
    from PyQt6.QtCore import Qt

    from vehicle_gui.verification.PropertyListModel import STALE_ROLE, PropertyListModel

    text = "@property p : Bool"
    before = RunInputs.of(text, ResourceChoices(parameters={"eps": "0.1"}))
    results = _results(_property("uses_eps", dependencies=["eps"]), _property("other"))
    results.set_current_inputs(before)
    results.mark_queued(["uses_eps", "other"], SETTINGS, before)
    for name in ("uses_eps", "other"):
        results.handle_event(PropertyFinish(scalar_address(name), result=Verified(())))
    model = PropertyListModel(results)
    assert [model.index(row, 0).data(STALE_ROLE) for row in range(2)] == [False, False]

    results.set_current_inputs(RunInputs.of(text, ResourceChoices(parameters={"eps": "0.2"})))
    uses_eps, other = model.index(0, 0), model.index(1, 0)
    assert uses_eps.data(STALE_ROLE) and not other.data(STALE_ROLE)
    assert "the parameter eps has changed" in uses_eps.data(Qt.ItemDataRole.ToolTipRole)
    assert other.data(Qt.ItemDataRole.ToolTipRole) is None


def test_changes_are_named() -> None:
    changes = [InputChange("specification"), InputChange("network", "f"), InputChange("parameter", "eps")]
    assert joined(changes) == "the specification, the network f and the parameter eps"
    assert joined(changes[1:2]) == "the network f"


def test_clearing_results_keeps_the_properties() -> None:
    results = _results(_property("p1"), _property("robust", dimensions=[2]))
    results.mark_queued(["p1", "robust"], SETTINGS, INPUTS)
    results.handle_event(PropertyFinish(scalar_address("p1"), result=Falsified(())))
    results.reset()
    assert results.counts() == {Status.NOT_CHECKED: 3}
    assert len(results.sub_properties("robust")) == 2


def test_changes_are_announced_together() -> None:
    results = _results(_property("p"))
    seen = []
    results.changed.connect(lambda: seen.append(True))
    results.mark_queued(["p"], SETTINGS, INPUTS)
    results.handle_event(PropertyStart(scalar_address("p"), 1))
    assert seen == []
    results.flush()
    assert seen == [True]
