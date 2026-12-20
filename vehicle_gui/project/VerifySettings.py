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

    def solver_missing(self) -> bool:
        """Whether a solver was chosen but is no longer there, e.g. since uninstalled."""
        return self.solver is not None and not self.solver.is_file()

    def ready(self) -> bool:
        """Whether there is a solver to verify with."""
        return self.solver is not None and not self.solver_missing()

    def summary(self) -> str:
        """One line describing the settings, e.g. "Marabou · 120 s limit"."""
        if self.solver is None:
            return "Choose a solver"
        if self.solver_missing():
            return f"{self.solver.name} isn't at {self.solver.parent} any more: choose a solver"
        limit = f"{self.timeout} s limit" if self.timeout is not None else "no time limit"
        return f"{self.solver.name} · {limit}"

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
