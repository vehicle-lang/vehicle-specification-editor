import os
from fractions import Fraction
from pathlib import Path

import pytest
from vehicle_lang.common.compiler._haskell.data import Conjunct, ConjunctAll, DisjunctAll, NonTrivial, Query, QuerySet, Trivial
from vehicle_lang.common.compiler._haskell.provenance import Provenance
from vehicle_lang.common.compiler._haskell.verification import PartitionPlan, QueryPlan, QuerySetPlan, QuerySetVariables
from vehicle_lang.common.compiler.list import PropertySummary
from vehicle_lang.verification import (
    Falsified,
    PropertyFinish,
    PropertyStart,
    QueryAddress,
    QueryError,
    QueryFinish,
    QuerySkipped,
    QueryStart,
    SolverTimedOut,
)

from vehicle_gui.project.ResourceChoices import ResourceChoices
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.details.plan_tree import Decided, Operator, QueryLeaf, plan_tree, queries
from vehicle_gui.verification.details.QueryStatus import QueryStatus, query_status
from vehicle_gui.verification.details.solver_answer import INPUTS, OUTPUTS, grouped
from vehicle_gui.verification.details.tree_layout import QueryBlock, lay_out
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address

RUN_INPUTS = RunInputs.of("", ResourceChoices())

P = scalar_address("p")


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QCoreApplication
    return QCoreApplication.instance() or QCoreApplication([])


def _query_set(first: int, partitions: list[int], negated: bool = True) -> Query:
    """A query set whose partitions have the given numbers of queries, numbered from `first`."""
    numbers = iter(range(first, first + sum(partitions)))
    return Query(
        QuerySet(
            negated,
            QuerySetPlan(
                QuerySetVariables((), ()),
                DisjunctAll(
                    tuple(
                        PartitionPlan((), DisjunctAll(tuple(QueryPlan(QueryAddress(next(numbers), P), (), {}, ()) for _ in range(size))))
                        for size in partitions
                    )
                ),
                "",
            ),
        )
    )


def test_a_negated_query_set_is_not_over_or_over_its_queries_from_every_partition() -> None:
    tree = plan_tree(NonTrivial(_query_set(1, [2, 1])))
    assert tree == Operator("NOT", (Operator("OR", (QueryLeaf(1), QueryLeaf(2), QueryLeaf(3)), under_not=True),))


def test_an_or_under_a_not_is_explained_in_terms_of_its_queries() -> None:
    from vehicle_gui.verification.details.operator_meaning import meaning

    tree = plan_tree(NonTrivial(Conjunct(ConjunctAll((_query_set(1, [2]), _query_set(2, [2], negated=False))))))
    [negated, plain] = tree.children
    assert "unsatisfiable for the NOT above" in meaning(negated.children[0])
    assert meaning(plain).startswith("True if any of the parts below is true")


def test_conjunctions_keep_their_structure_and_query_numbers() -> None:
    tree = plan_tree(NonTrivial(Conjunct(ConjunctAll((_query_set(1, [1]), _query_set(2, [2], negated=False))))))
    assert tree == Operator("AND", (Operator("NOT", (QueryLeaf(1),)), Operator("OR", (QueryLeaf(2), QueryLeaf(3)))))
    assert queries(tree) == [1, 2, 3]
    assert plan_tree(Trivial(True)) == Decided(True)


def test_many_queries_under_one_operator_share_a_block() -> None:
    tree = Operator("NOT", (Operator("OR", tuple(QueryLeaf(i) for i in range(1, 41))),))
    blocks = [box for box in lay_out(tree, lambda ids: (100, 100)).all() if isinstance(box.content, QueryBlock)]
    assert len(blocks) == 1 and blocks[0].content.query_ids == tuple(range(1, 41))


def test_query_statuses_follow_the_run() -> None:
    results = VerificationResults()
    results.set_properties([PropertySummary(Provenance(1, 1, 1, 2), "p", "Bool", [], [])])
    results.mark_queued(["p"], VerifySettings(solver=Path("/usr/bin/Marabou")), RUN_INPUTS)
    result = lambda: results.result(P)
    assert query_status(result(), 1) is QueryStatus.QUEUED

    results.handle_event(PropertyStart(P, 2))
    results.handle_event(QueryStart(QueryAddress(1, P)))
    assert query_status(result(), 1) is QueryStatus.SOLVING
    results.handle_event(QueryFinish(QueryAddress(1, P), False))
    results.handle_event(QueryStart(QueryAddress(2, P)))
    results.handle_event(QueryFinish(QueryAddress(2, P), True, {"x0": Fraction(1, 2)}))
    results.handle_event(QuerySkipped(QueryAddress(3, P)))
    results.handle_event(PropertyFinish(P, Falsified(())))
    assert [query_status(result(), q) for q in (1, 2, 3)] == [
        QueryStatus.UNSATISFIABLE,
        QueryStatus.SATISFIABLE,
        QueryStatus.NOT_NEEDED,
    ]
    assert result().queries[2].assignment == {"x0": Fraction(1, 2)}

    results.mark_queued(["p"], VerifySettings(solver=Path("/usr/bin/Marabou")), RUN_INPUTS)
    results.handle_event(PropertyStart(P, 2))
    results.handle_event(QueryStart(QueryAddress(1, P)))
    results.handle_event(QueryError(QueryAddress(1, P), SolverTimedOut(command=("marabou",))))
    assert [query_status(result(), q) for q in (1, 2)] == [QueryStatus.TIMED_OUT, QueryStatus.NOT_RUN]


def test_skipped_queries_are_not_needed_as_soon_as_vehicle_says_so() -> None:
    results = VerificationResults()
    results.set_properties([PropertySummary(Provenance(1, 1, 1, 2), "p", "Bool", [], [])])
    results.mark_queued(["p"], VerifySettings(), RUN_INPUTS)
    results.handle_event(PropertyStart(P, 3))
    results.handle_event(QueryStart(QueryAddress(1, P)))
    results.handle_event(QuerySkipped(QueryAddress(3, P)))
    assert [query_status(results.result(P), q) for q in (1, 2, 3)] == [
        QueryStatus.SOLVING,
        QueryStatus.QUEUED,
        QueryStatus.NOT_NEEDED,
    ]


def test_a_stopped_run_leaves_its_unfinished_queries_not_run() -> None:
    results = VerificationResults()
    results.set_properties([PropertySummary(Provenance(1, 1, 1, 2), "p", "Bool", [], [])])
    results.mark_queued(["p"], VerifySettings(), RUN_INPUTS)
    results.handle_event(PropertyStart(P, 2))
    results.handle_event(QueryStart(QueryAddress(1, P)))
    results.stop()
    assert query_status(results.result(P), 1) is QueryStatus.NOT_RUN
    assert query_status(results.result(P), 2) is QueryStatus.NOT_RUN


def test_solver_answers_are_grouped_into_inputs_and_outputs_in_natural_order() -> None:
    answer = grouped({"x10": Fraction(1), "y0": Fraction(2), "x2": Fraction(3)})
    assert [name for name, _ in answer[INPUTS]] == ["x2", "x10"]
    assert [name for name, _ in answer[OUTPUTS]] == ["y0"]
