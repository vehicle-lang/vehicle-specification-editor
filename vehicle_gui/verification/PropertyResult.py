import time
from dataclasses import dataclass, field
from typing import Optional

from vehicle_lang.verify import QueryFailure, Witness

from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status


@dataclass
class PropertyResult:
    """What verifying one property, or one sub-property, found."""

    status: Status = Status.NOT_CHECKED
    solver: str = ""  # The name of the solver, e.g. "Marabou".
    timeout: Optional[int] = None  # The time limit for each solver call, in seconds.
    started: Optional[float] = None  # `time.monotonic()` when it started.
    duration: Optional[float] = None  # How long it took, in seconds, once finished.
    witness: Optional[Witness] = None  # A counter-example if it fails; for an `exists`, why it holds.
    failure: Optional[QueryFailure] = None  # Why the solver couldn't decide it.
    queries: dict[int, QueryRun] = field(default_factory=dict)  # The queries the solver was given, by number.
    inputs: Optional[RunInputs] = None  # What it was verified with.

    def elapsed(self) -> Optional[float]:
        """How long it took, or has taken so far, in seconds."""
        if self.duration is not None:
            return self.duration
        if self.started is not None:
            return time.monotonic() - self.started
        return None

    def start(self) -> None:
        self.status = Status.VERIFYING
        self.started = time.monotonic()
        self.duration = None

    def finish(self, status: Status) -> None:
        self.status = status
        if self.started is not None:
            self.duration = time.monotonic() - self.started
