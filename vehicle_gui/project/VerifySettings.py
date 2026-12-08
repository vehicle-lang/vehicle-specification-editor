from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional


@dataclass(frozen=True)
class VerifySettings:
    """How to verify a specification: which solver to run, and how."""

    solver: Optional[Path] = None
    """The solver executable, or None if one hasn't been chosen yet."""

    timeout: Optional[int] = None
    """The time limit in seconds for each solver call, or None for no limit."""

    solver_args: tuple[str, ...] = ()
    """Extra arguments passed to the solver as written."""

    def to_json(self) -> dict[str, Any]:
        return {
            "solver": str(self.solver) if self.solver is not None else None,
            "timeout": self.timeout,
            "solverArgs": list(self.solver_args),
        }

    @staticmethod
    def from_json(data: dict[str, Any]) -> VerifySettings:
        """Reads settings written by `to_json`, using defaults for missing fields."""
        solver = data.get("solver")
        return VerifySettings(
            solver=Path(solver) if solver else None,
            timeout=data.get("timeout"),
            solver_args=tuple(data.get("solverArgs", ())),
        )
