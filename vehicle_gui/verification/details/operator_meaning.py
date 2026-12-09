"""What each operator of a query tree means, for its tooltip and for the panel beside the tree."""

_MEANINGS = {
    "NOT": (
        "Holds only if every query below is unsatisfiable, i.e. no counter-example exists. "
        "Verification stops at the first satisfiable query, whose values are a counter-example."
    ),
    "OR": "True if any of the parts below is true. They are checked in order, until one is.",
    "AND": "True only if all of the parts below are true. They are checked in order, until one isn't.",
}


def meaning(kind: str) -> str:
    """What the operator, "AND", "OR" or "NOT", means."""
    return _MEANINGS[kind]
