from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class InputChange:
    """One thing a result depends on that has changed since it was found."""

    kind: str  # "specification", "network", "dataset" or "parameter".
    name: Optional[str] = None  # The declaration's name; None for the specification itself.

    @property
    def text(self) -> str:
        """E.g. "the specification" or "the parameter epsilon"."""
        return "the specification" if self.name is None else f"the {self.kind} {self.name}"


def joined(changes: list[InputChange]) -> str:
    """E.g. "the specification, the network f and the parameter epsilon"."""
    parts = [change.text for change in changes]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
