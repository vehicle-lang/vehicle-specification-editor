from enum import Enum
from typing import Optional

from vehicle_lang.verification import SolverTimedOut

from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.Status import Status


class QueryStatus(Enum):
    """Where one query has got to."""

    UNSATISFIABLE = "Unsatisfiable"
    SATISFIABLE = "Satisfiable"
    SOLVING = "Solving"
    QUEUED = "Waiting"
    TIMED_OUT = "Timed out"
    FAILED = "Solver failed"
    NOT_NEEDED = "Not needed"  # The property was decided without it, so it was skipped.
    NOT_RUN = "Not run"  # The run ended, undecided or stopped, before it.
    NOT_CHECKED = "Not checked"

    @property
    def label(self) -> str:
        return self.value

    @property
    def is_pinned(self) -> bool:
        """One of the few that matter in a block of many queries."""
        return self in (QueryStatus.SATISFIABLE, QueryStatus.SOLVING, QueryStatus.TIMED_OUT, QueryStatus.FAILED)


def query_status(result: PropertyResult, query_id: int) -> QueryStatus:
    if query_id in result.skipped:
        return QueryStatus.NOT_NEEDED
    run: Optional[QueryRun] = result.queries.get(query_id)
    if run is not None:
        if run.failure is not None:
            return QueryStatus.TIMED_OUT if isinstance(run.failure, SolverTimedOut) else QueryStatus.FAILED
        if run.satisfiable is None:
            return QueryStatus.SOLVING if result.status is Status.VERIFYING else QueryStatus.NOT_RUN
        return QueryStatus.SATISFIABLE if run.satisfiable else QueryStatus.UNSATISFIABLE
    if result.status.is_active:
        return QueryStatus.QUEUED
    if result.status.is_decided:
        # Vehicle reports every query it skips; this is for results saved before skipped queries were kept.
        return QueryStatus.NOT_NEEDED
    if result.status is Status.UNDECIDED or result.queries:
        return QueryStatus.NOT_RUN
    return QueryStatus.NOT_CHECKED
