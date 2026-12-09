import hashlib
from dataclasses import dataclass

from vehicle_gui.project.ResourceChoices import ResourceChoices


@dataclass(frozen=True)
class RunInputs:
    """
    What a verification's results depend on: the specification's text and
    what was chosen for its networks, datasets and parameters. Results found
    with other inputs than the current ones may be out of date.
    """

    specification: str  # A digest of the text.
    networks: tuple[tuple[str, str], ...]
    datasets: tuple[tuple[str, str], ...]
    parameters: tuple[tuple[str, str], ...]

    @staticmethod
    def of(text: str, choices: ResourceChoices) -> "RunInputs":
        return RunInputs(
            specification=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            networks=_sorted(choices.networks),
            datasets=_sorted(choices.datasets),
            parameters=_sorted(choices.parameters),
        )

    def changes_since(self, earlier: "RunInputs") -> list[str]:
        """What differs from the earlier inputs, e.g. ["the specification", "the parameters"]."""
        parts = ("specification", "networks", "datasets", "parameters")
        return [f"the {part}" for part in parts if getattr(self, part) != getattr(earlier, part)]


def _sorted(choices: dict) -> tuple[tuple[str, str], ...]:
    return tuple(sorted((name, repr(value)) for name, value in choices.items()))
