from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Optional, Sequence

from vehicle_lang.common.compiler.list import LogicSummary

from vehicle_gui.project.ResourceChoices import ParameterValue

DEFAULT_LOGIC = "DL2Loss"
"""The logic `vehicle_lang.training.load_loss_functions` uses unless told otherwise."""


@dataclass(frozen=True)
class LogicChoice:
    """
    A differentiable logic chosen to turn a specification's properties into
    a loss, by name, and the values given to logics' parameters, as written.

    Values are kept by parameter name, not per logic, so that a parameter
    shared by several logics keeps its value when switching between them.
    """

    logic: Optional[str] = None
    """The logic's name, or None for the default."""

    values: tuple[tuple[str, ParameterValue], ...] = ()
    """Each parameter given a value, in name order, so that equal choices compare equal."""

    def resolve(self, logics: Sequence[LogicSummary]) -> Optional[LogicSummary]:
        """The logic chosen, if the specification has it, or else the default, or else the first."""
        by_name = {logic.name: logic for logic in logics}
        for name in (self.logic, DEFAULT_LOGIC):
            if name in by_name:
                return by_name[name]
        return logics[0] if logics else None

    def value(self, parameter: str) -> Optional[ParameterValue]:
        return dict(self.values).get(parameter)

    def values_for(self, logic: LogicSummary) -> dict[str, ParameterValue]:
        """The values given to the logic's parameters; those without one are left out."""
        values = dict(self.values)
        return {p.name: values[p.name] for p in logic.parameters if p.name in values}

    def with_logic(self, logic: str) -> LogicChoice:
        return replace(self, logic=logic)

    def with_value(self, parameter: str, value: Optional[ParameterValue]) -> LogicChoice:
        """With the parameter given the value, or none if None."""
        values = dict(self.values)
        if value is None:
            values.pop(parameter, None)
        else:
            values[parameter] = value
        return replace(self, values=tuple(sorted(values.items())))

    def to_json(self) -> dict[str, Any]:
        return {"logic": self.logic, "values": dict(self.values)}

    @staticmethod
    def from_json(data: dict[str, Any]) -> LogicChoice:
        values = data.get("values", {})
        return LogicChoice(
            logic=data.get("logic"),
            values=tuple(sorted((str(name), str(value)) for name, value in values.items())),
        )
