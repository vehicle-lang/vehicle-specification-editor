from __future__ import annotations

import hashlib
import json
from pathlib import Path

from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.settings import SPECS_DIR

_SETTINGS_VERSION = 1


class SpecProject:
    """
    The files the GUI keeps for one specification: the cache that verification
    writes its plans, queries and results to, and the specification's settings.

    They are kept in a folder of their own under `SPECS_DIR`, named after the
    specification's absolute path, so that different specifications never
    share a cache and the user's own folders are left untouched.
    """

    def __init__(self, specification: Path, root: Path = SPECS_DIR):
        self.specification = specification.resolve()
        self.directory = root / _folder_name(self.specification)

    @property
    def cache_dir(self) -> Path:
        """The cache passed to `vehicle_lang.verify`. Created when first used."""
        path = self.directory / "cache"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def _settings_path(self) -> Path:
        return self.directory / "settings.json"

    def load_verify_settings(self) -> VerifySettings:
        """The saved verify settings, or the defaults if none have been saved."""
        return VerifySettings.from_json(self._load_settings().get("verify", {}))

    def save_verify_settings(self, settings: VerifySettings) -> None:
        data = self._load_settings()
        data["verify"] = settings.to_json()
        self._save_settings(data)

    def _load_settings(self) -> dict:
        try:
            with open(self._settings_path, encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            return {}

    def _save_settings(self, data: dict) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        data["version"] = _SETTINGS_VERSION
        data["specification"] = str(self.specification)
        with open(self._settings_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)


def _folder_name(specification: Path) -> str:
    """A readable folder name that is unique to the specification's path."""
    digest = hashlib.sha256(str(specification).encode("utf-8")).hexdigest()
    return f"{specification.stem}-{digest[:12]}"
