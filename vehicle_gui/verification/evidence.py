"""
The evidence that decided a property: one part per top-level quantifier, all of
which are needed together, e.g. a witness for `exists x` and a proof that
nothing violates `forall y` for `(exists x . ...) and (forall y . ...)`.
"""

from typing import Optional, TypeAlias, Union

from vehicle_lang.verification import (
    CounterexampleFound,
    NoCounterexampleExists,
    NoWitnessExists,
    QuantifiedVariableAssignment,
    WitnessFound,
)

Witness: TypeAlias = dict[str, QuantifiedVariableAssignment]
"""The values of quantified variables, keyed by their names, in the order they are bound."""

Evidence: TypeAlias = Union[WitnessFound, NoCounterexampleExists, CounterexampleFound, NoWitnessExists]
"""One part of the evidence for a property: values the solver found, or its proof that there are none."""


def values(part: Evidence) -> Optional[Witness]:
    """The values the solver found, or None if it proved there are none."""
    if isinstance(part, (WitnessFound, CounterexampleFound)) and part.variables:
        return part.variables
    return None


def has_values(evidence: tuple[Evidence, ...]) -> bool:
    return any(values(part) is not None for part in evidence)


def variable_names(part: Evidence) -> tuple[str, ...]:
    if isinstance(part, (WitnessFound, CounterexampleFound)):
        return tuple(part.variables)
    return part.variables


def quantifier_text(part: Evidence) -> str:
    """The quantifier the part is about, as written in a specification, e.g. `forall x y`; empty if it has none."""
    names = variable_names(part)
    if not names:
        return ""
    quantifier = "exists" if isinstance(part, (WitnessFound, NoWitnessExists)) else "forall"
    return " ".join((quantifier, *names))


def description(part: Evidence) -> str:
    """What the part shows, for people to read."""
    match part:
        case WitnessFound():
            return "Values that make it true" if part.variables else "Shown to be true"
        case CounterexampleFound():
            return "Values that make it false" if part.variables else "Shown to be false"
        case NoCounterexampleExists():
            return "Proved: nothing makes it false"
        case NoWitnessExists():
            return "Proved: nothing makes it true"


def file_name(property_name: str, part: Evidence, whole: bool) -> str:
    """The name to save the part's values as; `whole` if the part is all the evidence there is."""
    kind = "witness" if isinstance(part, WitnessFound) else "counter-example"
    names = variable_names(part)
    suffix = "-" + "-".join(names) if names and not whole else ""
    return f"{property_name}-{kind}{suffix}.json"
