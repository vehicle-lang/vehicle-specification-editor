from collections.abc import Iterable
from enum import Enum


class Status(Enum):
    """Where a property, or one of its sub-properties, has got to."""

    NOT_CHECKED = "Not checked"
    QUEUED = "Waiting"
    VERIFYING = "Verifying"
    HOLDS = "Holds"
    FAILS = "Fails"
    UNDECIDED = "Undecided"

    @property
    def label(self) -> str:
        return self.value

    @property
    def is_active(self) -> bool:
        """Part of a run that hasn't finished."""
        return self in (Status.QUEUED, Status.VERIFYING)

    @property
    def is_decided(self) -> bool:
        return self in (Status.HOLDS, Status.FAILS)


def combined_status(statuses: Iterable[Status]) -> Status:
    """
    The status of a property with sub-properties: it fails if any of them
    fails, holds only if all of them hold, and is otherwise as far along as
    the least finished of them.
    """
    statuses = set(statuses)
    if not statuses:
        return Status.NOT_CHECKED
    for status in (Status.FAILS, Status.VERIFYING, Status.QUEUED, Status.UNDECIDED, Status.NOT_CHECKED):
        if status in statuses:
            return status
    return Status.HOLDS
