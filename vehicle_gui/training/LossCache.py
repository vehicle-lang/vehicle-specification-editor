from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional

from vehicle_gui.training.LossKey import LossKey


@dataclass(frozen=True)
class LossResult:
    """A generated loss function's source, or why Vehicle couldn't generate it."""

    source: Optional[str] = None
    error: Optional[str] = None


class LossCache:
    """
    The loss functions generated this session, so that going back to one,
    e.g. switching back to a logic or to a specification, shows it at once.
    Keeps the most recently used, up to a limit.
    """

    LIMIT = 32

    def __init__(self, limit: int = LIMIT):
        self._limit = limit
        self._results: OrderedDict[LossKey, LossResult] = OrderedDict()

    def get(self, key: LossKey) -> Optional[LossResult]:
        result = self._results.get(key)
        if result is not None:
            self._results.move_to_end(key)
        return result

    def put(self, key: LossKey, result: LossResult) -> None:
        self._results[key] = result
        self._results.move_to_end(key)
        while len(self._results) > self._limit:
            self._results.popitem(last=False)
