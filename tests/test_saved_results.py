import os
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest
from vehicle_lang.common.compiler._haskell.data import DenseTensor
from vehicle_lang.common.compiler._haskell.provenance import Provenance
from vehicle_lang.common.compiler.list import PropertySummary
from vehicle_lang.verification import (
    CounterexampleFound,
    NoWitnessExists,
    PropertyAddress,
    QuantifiedVariableAssignment,
    QueryAddress,
    SolverFailed,
    SolverTimedOut,
)

from vehicle_gui.project.ResourceChoices import ResourceChoices
from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.result_codec import result_from_json, result_to_json
from vehicle_gui.verification.ResultsStore import ResultsStore, last_counts
from vehicle_gui.verification.InputChange import InputChange
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address
from vehicle_gui.verification.wording import results_summary

P = scalar_address("p")
INPUTS = RunInputs.of("@property p : Bool", ResourceChoices(parameters={"eps": "0.1"}))


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


def _property(name: str, dimensions: list[int] | None = []) -> PropertySummary:
    return PropertySummary(provenance=Provenance(1, 1, 1, 2), name=name, typeText="Bool", dimensions=dimensions, dependencies=[])


def _failing() -> PropertyResult:
    return PropertyResult(
        status=Status.FAILS,
        solver="Marabou",
        timeout=60,
        duration=1.5,
        evidence=(
            CounterexampleFound(QueryAddress(2, P), {
                "x": QuantifiedVariableAssignment("Input", DenseTensor((2,), (Fraction(1, 3), Fraction(-2)))),
                "r": QuantifiedVariableAssignment("Pair", {"a": DenseTensor((), (Fraction(5),))}),
            }),
            NoWitnessExists((QueryAddress(1, P),), ("y",)),
        ),
        total_queries=3,
        queries={
            1: QueryRun(duration=0.5, satisfiable=False),
            2: QueryRun(duration=1.0, satisfiable=True, assignment={"x0": Fraction(1, 3), "y0": Fraction(7, 2)}),
        },
        skipped={3},
        inputs=INPUTS,
    )


def test_results_are_written_and_read_back_unchanged() -> None:
    timed_out = PropertyResult(
        status=Status.UNDECIDED,
        solver="Marabou",
        failure=SolverTimedOut(command=("Marabou", "q.txt")),
        queries={1: QueryRun(duration=60.0, failure=SolverTimedOut(command=("Marabou", "q.txt")))},
    )
    crashed = PropertyResult(
        status=Status.UNDECIDED,
        failure=SolverFailed(command=("m",), kind="exit", reason="bad", exit_code=3),
    )
    for address, result in [
        (scalar_address("p"), _failing()),
        (PropertyAddress("robust", (3, 0)), timed_out),
        (scalar_address("q"), crashed),
    ]:
        read_address, read = result_from_json(result_to_json(address, result))
        assert read_address == address
        assert read.status is result.status and read.evidence == result.evidence
        assert read.failure == result.failure and read.inputs == result.inputs
        assert read.elapsed() == result.duration
        assert read.total_queries == result.total_queries and read.skipped == result.skipped
        assert {query: (run.satisfiable, run.assignment, run.failure, run.duration) for query, run in read.queries.items()} == {
            query: (run.satisfiable, run.assignment, run.failure, run.duration) for query, run in result.queries.items()
        }


def test_a_witness_saved_by_an_earlier_version_is_read_as_evidence_from_the_last_satisfiable_query() -> None:
    data = result_to_json(P, _failing())
    data["witness"] = {"x": {"type": "Input", "value": {"shape": [2], "values": ["1/3", "-2"]}}}
    del data["evidence"]
    _, read = result_from_json(data)
    assert read.evidence == (CounterexampleFound(QueryAddress(2, P), {"x": _failing().evidence[0].variables["x"]}),)

    data["queries"] = {}
    _, read = result_from_json(data)
    assert read.evidence == ()


def test_witnesses_saved_without_their_types_are_read_with_the_type_of_their_shape() -> None:
    data = result_to_json(P, _failing())
    data["witness"] = {"x": {"shape": [2], "values": ["1/3", "-2"]}, "s": {"shape": [], "values": ["1"]}}
    del data["evidence"], data["skipped"], data["total_queries"]
    _, read = result_from_json(data)
    assert {name: variable.type_name for name, variable in read.evidence[0].variables.items()} == {
        "x": "Tensor Real [2]",
        "s": "Real",
    }
    assert read.skipped == set() and read.total_queries is None


def test_results_come_back_when_a_specification_is_opened_again(tmp_path: Path) -> None:
    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    results = VerificationResults()
    store = ResultsStore(results)
    store.open(project)
    results.set_properties([_property("p"), _property("q"), _property("robust", dimensions=[4])])
    results.restore({scalar_address("p"): _failing(), PropertyAddress("robust", (1,)): PropertyResult(status=Status.HOLDS)})
    store.save()
    assert last_counts(project) == Counter({Status.FAILS: 1, Status.HOLDS: 1, Status.NOT_CHECKED: 4})

    store.open(None)
    assert results.counts() == Counter()

    store.open(project)
    results.set_properties([_property("p"), _property("q"), _property("robust", dimensions=[4])])
    assert results.status(scalar_address("p")) is Status.FAILS
    assert results.result(scalar_address("p")).evidence == _failing().evidence
    assert results.status(PropertyAddress("robust", (1,))) is Status.HOLDS
    assert len(results.sub_properties("robust")) == 4


def test_what_was_saved_stays_until_the_properties_are_known(tmp_path: Path) -> None:
    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    results = VerificationResults()
    store = ResultsStore(results)
    store.open(project)
    results.set_properties([_property("p")])
    results.restore({scalar_address("p"): _failing()})
    store.save()

    store.open(None)
    store.open(project)
    store.save()  # Before the specification's properties are known, e.g. it no longer type-checks.
    assert last_counts(project) == Counter({Status.FAILS: 1})


def test_unfinished_results_are_not_kept(tmp_path: Path) -> None:
    results = VerificationResults()
    results.set_properties([_property("p"), _property("q")])
    results.mark_queued(["p", "q"], _settings(), INPUTS)
    assert results.finished() == {}
    assert results.counts(finished_only=True) == Counter({Status.NOT_CHECKED: 2})


def test_replacing_a_chosen_file_changes_the_inputs(tmp_path: Path) -> None:
    network = tmp_path / "net.onnx"
    network.write_bytes(b"1")
    choices = ResourceChoices(networks={"n": network})
    before = RunInputs.of("text", choices)
    network.write_bytes(b"22")
    assert RunInputs.of("text", choices).changes_since(before) == [InputChange("network", "n")]
    assert RunInputs.of("text", choices).changes_since(before, depends_on=["other"]) == []
    assert RunInputs.from_json(before.to_json()) == before


def test_last_results_are_summarised() -> None:
    assert results_summary(Counter({Status.HOLDS: 3, Status.FAILS: 5, Status.UNDECIDED: 2})) == "3 hold · 5 fail · 2 undecided"
    assert results_summary(Counter({Status.HOLDS: 1})) == "1 holds"
    assert results_summary(Counter({Status.NOT_CHECKED: 4})) == "Not checked yet"


def _settings():
    from vehicle_gui.project.VerifySettings import VerifySettings
    return VerifySettings(solver=Path("/usr/bin/Marabou"))
