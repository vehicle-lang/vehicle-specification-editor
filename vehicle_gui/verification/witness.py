from typing import Optional, TypeAlias

from vehicle_lang.verification import (
    CounterexampleFound,
    PropertyResult,
    QuantifiedVariableAssignment,
    WitnessFound,
)

Witness: TypeAlias = dict[str, QuantifiedVariableAssignment]
"""The values of a property's quantified variables, keyed by their names, in the order they are bound."""


def witness_of(result: PropertyResult) -> Optional[Witness]:
    """
    The values the solver found that decided a property: a counter-example if
    it fails, or for an `exists`, why it holds. None if the solver proved it
    without finding any, e.g. for a `forall` that holds. Only the first values
    found are kept if several quantifiers decided it.
    """
    for evidence in result.evidence:
        if isinstance(evidence, (WitnessFound, CounterexampleFound)):
            return evidence.variables
    return None
