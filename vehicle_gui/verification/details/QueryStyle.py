"""How each query status is drawn: the property statuses' colours, by what each means."""

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.details.QueryStatus import QueryStatus
from vehicle_gui.verification.StatusStyle import StatusColours

QUERY_COLOURS = {
    QueryStatus.UNSATISFIABLE: StatusColours(Colors.HOLDS, Colors.HOLDS_TEXT, Colors.HOLDS_BACKGROUND),
    QueryStatus.SATISFIABLE: StatusColours(Colors.FAILS, Colors.FAILS_TEXT, Colors.FAILS_BACKGROUND),
    # Lighter than unsatisfiable, so a block's squares tell them apart.
    QueryStatus.SOLVING: StatusColours(Colors.RUNNING, Colors.ACCENT_TEXT, Colors.SELECTED_BACKGROUND),
    QueryStatus.QUEUED: StatusColours(Colors.NOT_CHECKED, Colors.TEXT_SECONDARY, Colors.SURFACE),
    QueryStatus.TIMED_OUT: StatusColours(Colors.UNDECIDED, Colors.UNDECIDED_TEXT, Colors.UNDECIDED_BACKGROUND),
    QueryStatus.FAILED: StatusColours(Colors.UNDECIDED, Colors.UNDECIDED_TEXT, Colors.UNDECIDED_BACKGROUND),
    QueryStatus.NOT_NEEDED: StatusColours(Colors.BORDER_STRONG, Colors.TEXT_SECONDARY, Colors.SURFACE),
    QueryStatus.NOT_RUN: StatusColours(Colors.BORDER_STRONG, Colors.TEXT_SECONDARY, Colors.SURFACE),
    QueryStatus.NOT_CHECKED: StatusColours(Colors.BORDER_STRONG, Colors.TEXT_SECONDARY, Colors.SURFACE),
}

# The order of the legend and the summary.
QUERY_ORDER = list(QUERY_COLOURS)
