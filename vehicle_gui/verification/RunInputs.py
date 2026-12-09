import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vehicle_gui.project.ResourceChoices import ResourceChoices

Entries = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RunInputs:
    """
    What a verification's results depend on: the specification's text, the
    networks and datasets chosen, as their files were then, and the values
    of the parameters. Results found with other inputs than the current ones
    may be out of date.
    """

    specification: str  # A digest of the text.
    networks: Entries  # (name, the file and when it was last changed)
    datasets: Entries
    parameters: Entries

    @staticmethod
    def of(text: str, choices: ResourceChoices) -> "RunInputs":
        return RunInputs(
            specification=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            networks=_files(choices.networks),
            datasets=_files(choices.datasets),
            parameters=_sorted({name: repr(value) for name, value in choices.parameters.items()}),
        )

    def changes_since(self, earlier: "RunInputs") -> list[str]:
        """What differs from the earlier inputs, e.g. ["the specification", "the parameters"]."""
        return [f"the {part}" for part in _PARTS if getattr(self, part) != getattr(earlier, part)]

    def to_json(self) -> dict[str, Any]:
        return {
            "specification": self.specification,
            **{part: [list(entry) for entry in getattr(self, part)] for part in _ENTRY_PARTS},
        }

    @staticmethod
    def from_json(data: dict[str, Any]) -> "RunInputs":
        return RunInputs(
            specification=str(data["specification"]),
            **{part: tuple((str(name), str(value)) for name, value in data[part]) for part in _ENTRY_PARTS},
        )


_ENTRY_PARTS = ("networks", "datasets", "parameters")
_PARTS = ("specification",) + _ENTRY_PARTS


def _files(choices: dict[str, Path]) -> Entries:
    return _sorted({name: _file_state(path) for name, path in choices.items()})


def _file_state(path: Path) -> str:
    """The file, and its size and modification time, so that replacing it counts as a change."""
    try:
        stat = path.stat()
    except OSError:
        return f"{path} (missing)"
    return f"{path} ({stat.st_size} bytes, modified {stat.st_mtime_ns})"


def _sorted(entries: dict[str, str]) -> Entries:
    return tuple(sorted(entries.items()))
