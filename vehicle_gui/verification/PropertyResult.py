import time
from dataclasses import dataclass, field
from typing import Optional

from vehicle_lang.verification import QueryFailure

from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.evidence import Evidence


@dataclass
class PropertyResult:
    """What verifying one property, or one sub-property, found."""

    status: Status = Status.NOT_CHECKED
    solver: str = ""  # The name of the solver, e.g. "Marabou".
    timeout: Optional[int] = None  # The time limit for each solver call, in seconds.
    started: Optional[float] = None  # When it started, as `time.time()`.
    duration: Optional[float] = None  # How long it took, in seconds, once finished.
    # Why it holds or fails: one part per top-level quantifier, all needed together. Empty if decided without the solver.
    evidence: tuple[Evidence, ...] = ()
    failure: Optional[QueryFailure] = None  # Why the solver couldn't decide it.
    total_queries: Optional[int] = None  # How many queries it has, once it has started.
    queries: dict[int, QueryRun] = field(default_factory=dict)  # The queries the solver was given, by number.
    skipped: set[int] = field(default_factory=set)  # The queries not needed, as it was decided without them.
    inputs: Optional[RunInputs] = None  # What it was verified with.

    def elapsed(self) -> Optional[float]:
        """How long it took, or has taken so far, in seconds."""
        if self.duration is not None:
            return self.duration
        if self.started is not None:
            return time.time() - self.started
        return None

    def queries_done(self) -> int:
        """How many of its queries the solver has finished with or didn't need to run."""
        return len(self.skipped) + sum(1 for run in self.queries.values() if run.duration is not None)

    def start(self, timestamp: float, total_queries: int) -> None:
        self.status = Status.VERIFYING
        self.started = timestamp
        self.duration = None
        self.total_queries = total_queries
        self.queries = {}
        self.skipped = set()

    def finish(self, status: Status, timestamp: float) -> None:
        self.status = status
        if self.started is not None:
            self.duration = timestamp - self.started
