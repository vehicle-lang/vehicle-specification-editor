from dataclasses import dataclass, field
from pathlib import Path

from vehicle_lang.common.compiler.list import PropertySummary


@dataclass
class ResourceInputsModel:
    """
    The resources the user has given for a specification's declarations,
    by declaration name, and the properties it declares.
    """

    networks: dict[str, Path] = field(default_factory=dict)
    datasets: dict[str, Path] = field(default_factory=dict)
    parameters: dict[str, float | int | bool] = field(default_factory=dict)
    properties: list[PropertySummary] = field(default_factory=list)
