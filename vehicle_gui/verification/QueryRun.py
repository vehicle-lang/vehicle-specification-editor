import time
from dataclasses import dataclass, field
from typing import Optional

from vehicle_lang.verification import QueryFailure, QueryVariableAssignment


@dataclass
class QueryRun:
    """What the solver did with one query of a property."""

    started: float = field(default_factory=time.time)  # When the solver started it, as `time.time()`.
    duration: Optional[float] = None  # How long it took, in seconds, once finished.
    satisfiable: Optional[bool] = None  # The answer, once the solver decided it.
    assignment: Optional[QueryVariableAssignment] = None  # The solver's answer, if satisfiable.
    failure: Optional[QueryFailure] = None  # Why the solver didn't decide it.

    def elapsed(self) -> float:
        return self.duration if self.duration is not None else time.time() - self.started

    def finish(self, timestamp: float) -> None:
        """The solver finished with it at `timestamp`, as `time.time()`."""
        self.duration = timestamp - self.started
