"""
A property's verification plan as a tree to draw: operators over the
numbered queries the solver is asked, in the order they are run.
"""

from dataclasses import dataclass
from typing import Union

from vehicle_lang.common.compiler._haskell.data import (
    BooleanExpr, Conjunct, Disjunct, NonTrivial, Query, QuerySet, Trivial,
)
from vehicle_lang.common.compiler._haskell.verification import PropertyPlan, QuerySetPlan


@dataclass(frozen=True)
class QueryLeaf:
    """A query, numbered from 1 as in `QueryAddress.queryID`."""

    query_id: int


@dataclass(frozen=True)
class Operator:
    """
    AND, OR or NOT over its children. An OR under a NOT joins the queries
    the NOT asks about, so means something different from one above it.
    """

    kind: str  # "AND", "OR" or "NOT"
    children: tuple["PlanNode", ...]
    under_not: bool = False


@dataclass(frozen=True)
class Decided:
    """A property decided while it was compiled, so without queries."""

    value: bool


PlanNode = Union[QueryLeaf, Operator, Decided]


def plan_tree(plan: PropertyPlan) -> PlanNode:
    if isinstance(plan, Trivial):
        return Decided(plan.value)
    assert isinstance(plan, NonTrivial)
    return _expression(plan.value)


def queries(node: PlanNode) -> list[int]:
    """The numbers of the queries under the node, in order."""
    if isinstance(node, QueryLeaf):
        return [node.query_id]
    if isinstance(node, Operator):
        return [query for child in node.children for query in queries(child)]
    return []


def _expression(expr: BooleanExpr[QuerySet[QuerySetPlan]]) -> PlanNode:
    if isinstance(expr, Query):
        return _query_set(expr.value)
    if isinstance(expr, Conjunct):
        return Operator("AND", tuple(_expression(child) for child in expr.conjuncts.unConjunctAll))
    assert isinstance(expr, Disjunct)
    return Operator("OR", tuple(_expression(child) for child in expr.disjuncts.unDisjunctAll))


def _query_set(query_set: QuerySet[QuerySetPlan]) -> PlanNode:
    # Satisfied if any query of any partition is: one OR over all of them.
    leaves = tuple(
        QueryLeaf(query.queryAddress.queryID)
        for partition in query_set.querySet.partitions.unDisjunctAll
        for query in partition.partitionQueries.unDisjunctAll
    )
    node: PlanNode = leaves[0] if len(leaves) == 1 else Operator("OR", leaves, under_not=query_set.negated)
    return Operator("NOT", (node,)) if query_set.negated else node
