from pathlib import Path
from typing import Optional

from vehicle_lang.verify import PropertyAddress, QueryAddress, VerificationCacheError
from vehicle_lang.verify._address import property_plan_path, query_path
from vehicle_lang.verify._plan import read_property_plan_file

from vehicle_gui.verification.details.plan_tree import PlanNode, plan_tree


class QueryPlans:
    """
    The verification plans and query files that Vehicle writes to the
    specification's cache when it compiles it. A plan is read again when its
    file changes, i.e. after the specification is compiled again.
    """

    def __init__(self):
        self._cache: Optional[Path] = None
        self._trees: dict[PropertyAddress, tuple[float, PlanNode]] = {}

    def set_cache(self, cache: Optional[Path]) -> None:
        self._cache = cache
        self._trees.clear()

    def tree(self, address: PropertyAddress) -> Optional[PlanNode]:
        """The property's plan, or None if it hasn't been compiled (or its plan can't be read)."""
        if self._cache is None:
            return None
        file = property_plan_path(self._cache, address)
        try:
            modified = file.stat().st_mtime
        except OSError:
            return None
        known = self._trees.get(address)
        if known is None or known[0] != modified:
            try:
                known = (modified, plan_tree(read_property_plan_file(file)))
            except VerificationCacheError:
                return None
            self._trees[address] = known
        return known[1]

    def query_file(self, address: QueryAddress) -> Optional[Path]:
        """The file the query was written to for the solver, if there is one."""
        if self._cache is None:
            return None
        file = query_path(self._cache, address)
        return file if file.is_file() else None
