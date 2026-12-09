import json
from pathlib import Path

from vehicle_gui.settings import VEHICLE_DIR

_MAX_ENTRIES = 10


class RecentSpecs:
    """The specifications opened most recently, newest first, kept between sessions."""

    def __init__(self, file: Path = VEHICLE_DIR / "recent.json"):
        self._file = file

    def paths(self) -> list[Path]:
        """The recent specifications that still exist."""
        return [path for path in self._load() if path.is_file()]

    def add(self, path: Path) -> None:
        """Records that the specification was just opened or saved."""
        path = path.resolve()
        paths = [path] + [p for p in self._load() if p != path]
        self._save(paths[:_MAX_ENTRIES])

    def remove(self, path: Path) -> None:
        path = path.resolve()
        self._save([p for p in self._load() if p != path])

    def _load(self) -> list[Path]:
        try:
            with open(self._file, encoding="utf-8") as file:
                return [Path(p) for p in json.load(file)]
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save(self, paths: list[Path]) -> None:
        self._file.parent.mkdir(parents=True, exist_ok=True)
        with open(self._file, "w", encoding="utf-8") as file:
            json.dump([str(p) for p in paths], file, indent=2)
