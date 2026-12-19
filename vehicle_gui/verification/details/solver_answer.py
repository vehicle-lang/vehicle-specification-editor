"""A solver's answer to a query: its variables, in order and grouped as the network inputs and outputs."""

import re
from fractions import Fraction

from vehicle_lang.verification import QueryVariableAssignment

INPUTS = "Network inputs"
OUTPUTS = "Network outputs"
OTHERS = "Other variables"

# Queries name the inputs x… and the outputs y… (e.g. `x0` for Marabou, `X_0` in VNN-LIB).
_GROUPS = [(re.compile(r"^(?:\w*_)?[xX]\b|^[xX][\d_\[]"), INPUTS), (re.compile(r"^(?:\w*_)?[yY]\b|^[yY][\d_\[]"), OUTPUTS)]


def variable_group(name: str) -> str:
    for pattern, group in _GROUPS:
        if pattern.search(name):
            return group
    return OTHERS


def grouped(assignment: QueryVariableAssignment) -> dict[str, list[tuple[str, Fraction]]]:
    """The values by group (inputs, then outputs, then any others), each in natural order (x2 before x10)."""
    groups: dict[str, list[tuple[str, Fraction]]] = {INPUTS: [], OUTPUTS: [], OTHERS: []}
    for name in sorted(assignment, key=_natural):
        groups[variable_group(name)].append((name, assignment[name]))
    return {group: values for group, values in groups.items() if values}


def decimal(value: Fraction) -> str:
    return f"{float(value):.6g}"


def _natural(name: str) -> list:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]
