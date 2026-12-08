from dataclasses import dataclass, field
from pathlib import Path

from vehicle_lang.list import PropertySummary

from vehicle_gui.VariableRenders import VariableRenderer


@dataclass
class ResourceInputsModel:
    """
    The resources the user has given for a specification's declarations,
    by declaration name, and the properties it declares.
    """

    networks: dict[str, Path] = field(default_factory=dict)
    datasets: dict[str, Path] = field(default_factory=dict)
    parameters: dict[str, float | int | bool] = field(default_factory=dict)
    types: dict[str, type[VariableRenderer]] = field(default_factory=dict)
    """The renderer chosen for each type synonym."""
    properties: list[PropertySummary] = field(default_factory=list)
