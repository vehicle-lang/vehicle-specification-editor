"""What each operator of a query tree means, for its tooltip and for the panel beside the tree."""

from vehicle_gui.verification.details.plan_tree import Operator

_MEANINGS = {
    "NOT": (
        "Holds only if every query below is unsatisfiable, i.e. no counter-example exists. "
        "Verification stops at the first satisfiable query, whose values are a counter-example."
    ),
    "OR": "True if any of the parts below is true. They are checked in order, until one is.",
    "AND": "True only if all of the parts below are true. They are checked in order, until one isn't.",
}

# Under a NOT, an OR joins queries, and only their satisfiability matters. (An AND is never under a NOT.)
_OR_UNDER_NOT = (
    "Satisfiable if any query below is satisfiable, so all of them must be unsatisfiable for the NOT above "
    "to hold. They are checked in order, until one is satisfiable."
)


def meaning(operator: Operator) -> str:
    """What the operator means, where it is in its tree."""
    if operator.kind == "OR" and operator.under_not:
        return _OR_UNDER_NOT
    return _MEANINGS[operator.kind]
