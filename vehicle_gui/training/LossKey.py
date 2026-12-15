import hashlib
from dataclasses import dataclass
from pathlib import Path

from vehicle_gui.project.ResourceChoices import ParameterValue


@dataclass(frozen=True)
class LossKey:
    """
    What a loss function is generated from: a saved specification, as its
    text is, a logic, and the values given to the logic's parameters.
    """

    path: Path
    digest: str  # Of the saved text, so saving the same text again finds the same loss function.
    logic: str
    values: tuple[tuple[str, ParameterValue], ...] = ()

    @classmethod
    def of(cls, path: Path, logic: str, values: dict[str, ParameterValue]) -> "LossKey":
        """The key for the specification as it is saved now. Raises OSError if it can't be read."""
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return cls(path.resolve(), digest, logic, tuple(sorted(values.items())))

    def arguments(self) -> list[str]:
        """The arguments for `generate_loss`."""
        return [str(self.path), self.logic, *(f"{name}={value}" for name, value in self.values)]
