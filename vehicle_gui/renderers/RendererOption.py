from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RendererOption:
    """A renderer offered for a type, with why it can't draw the type if it can't."""

    name: str
    unavailable: Optional[str] = None  # From `VariableRenderer.supports_variable_type`.
    custom: bool = False
    """The user's own rather than built in."""

    @property
    def available(self) -> bool:
        return self.unavailable is None
