from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ParameterValue = str
"""A parameter's value as the user wrote it; Vehicle reads it, and says if it isn't one of the parameter's type."""


@dataclass
class ResourceChoices:
    """
    What the user has chosen for a specification's declarations, by
    declaration name: the files for its networks and datasets, the values of
    its parameters, and the renderer, by name, for each of its types.
    """

    networks: dict[str, Path] = field(default_factory=dict)
    datasets: dict[str, Path] = field(default_factory=dict)
    parameters: dict[str, ParameterValue] = field(default_factory=dict)
    renderers: dict[str, str] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not (self.networks or self.datasets or self.parameters or self.renderers)

    def to_json(self) -> dict[str, Any]:
        return {
            "networks": {name: str(path) for name, path in self.networks.items()},
            "datasets": {name: str(path) for name, path in self.datasets.items()},
            "parameters": dict(self.parameters),
            "renderers": dict(self.renderers),
        }

    @staticmethod
    def from_json(data: dict[str, Any]) -> ResourceChoices:
        return ResourceChoices(
            networks={name: Path(path) for name, path in data.get("networks", {}).items()},
            datasets={name: Path(path) for name, path in data.get("datasets", {}).items()},
            parameters={name: _parameter_text(value) for name, value in data.get("parameters", {}).items()},
            renderers=dict(data.get("renderers", {})),
        )


def _parameter_text(value: Any) -> ParameterValue:
    """Earlier versions saved values read by the GUI, as numbers and booleans, rather than text."""
    return value if isinstance(value, str) else str(value)
