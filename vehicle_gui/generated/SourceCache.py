from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional

from vehicle_gui.generated.SourceKey import SourceKey


@dataclass(frozen=True)
class SourceResult:
    """Generated source, or why Vehicle couldn't generate it."""

    source: Optional[str] = None
    error: Optional[str] = None


class SourceCache:
    """
    The sources generated this session, so that going back to one, e.g.
    switching back to a logic or to a specification, shows it at once.
    Keeps the most recently used, up to a limit.
    """

    LIMIT = 32

    def __init__(self, limit: int = LIMIT):
        self._limit = limit
        self._results: OrderedDict[SourceKey, SourceResult] = OrderedDict()

    def get(self, key: SourceKey) -> Optional[SourceResult]:
        result = self._results.get(key)
        if result is not None:
            self._results.move_to_end(key)
        return result

    def put(self, key: SourceKey, result: SourceResult) -> None:
        self._results[key] = result
        self._results.move_to_end(key)
        while len(self._results) > self._limit:
            self._results.popitem(last=False)
