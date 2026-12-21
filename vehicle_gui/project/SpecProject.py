from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.project.ResourceChoices import ResourceChoices
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.settings import SPECS_DIR

_SETTINGS_VERSION = 1


class SpecProject:
    """
    The files the GUI keeps for one specification: the cache that verification
    writes its plans, queries and results to, the specification's settings,
    and its last results.

    They are kept in a folder of their own under `SPECS_DIR`, named after the
    specification's absolute path, so that different specifications never
    share a cache and the user's own folders are left untouched.
    """

    def __init__(self, specification: Path, root: Path = SPECS_DIR):
        self.specification = specification.resolve()
        self.directory = root / _folder_name(self.specification)

    def copy_to(self, specification: Path) -> SpecProject:
        """
        Copies the cache and settings to the project of a copy of the
        specification, e.g. after "Save as…", and returns that project.
        """
        copy = SpecProject(specification, root=self.directory.parent)
        if self.directory.is_dir() and copy.directory != self.directory:
            shutil.copytree(self.directory, copy.directory, dirs_exist_ok=True)
            if self._settings_path.is_file():
                copy._save_settings(copy._load_settings())
        return copy

    def delete(self) -> None:
        """Deletes the cache, settings and results; the specification itself is left alone."""
        shutil.rmtree(self.directory, ignore_errors=True)

    @property
    def cache_dir(self) -> Path:
        """The cache passed to `vehicle_lang.verification.verify`. Created when first used."""
        path = self.directory / "cache"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def _settings_path(self) -> Path:
        return self.directory / "settings.json"

    @property
    def _results_path(self) -> Path:
        return self.directory / "results.json"

    def load_results(self) -> dict:
        """The last results saved, as `save_results` was given them; empty if there are none or they can't be read."""
        try:
            with open(self._results_path, encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def save_results(self, data: dict) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        # Written beside it first, so that a crash while writing leaves the last results whole.
        partial = self._results_path.with_suffix(".json.partial")
        with open(partial, "w", encoding="utf-8") as file:
            json.dump(data, file)
        partial.replace(self._results_path)

    def load_verify_settings(self) -> VerifySettings:
        """The saved verify settings, or the defaults if none have been saved."""
        return VerifySettings.from_json(self._load_section("verify"))

    def save_verify_settings(self, settings: VerifySettings) -> None:
        self._save_section("verify", settings.to_json())

    def load_resource_choices(self) -> ResourceChoices:
        """The networks, datasets, parameters and renderers last chosen, if any."""
        return ResourceChoices.from_json(self._load_section("resources"))

    def save_resource_choices(self, choices: ResourceChoices) -> None:
        self._save_section("resources", choices.to_json())

    def load_training_logic(self) -> LogicChoice:
        """The logic, and its parameters' values, last chosen on the Training page, if any."""
        return LogicChoice.from_json(self._load_section("trainingLogic"))

    def save_training_logic(self, choice: LogicChoice) -> None:
        self._save_section("trainingLogic", choice.to_json())

    def load_itp_target(self) -> str | None:
        """The name of the theorem prover last chosen on the ITP page, if any."""
        return self._load_section("itp").get("target")

    def save_itp_target(self, name: str) -> None:
        self._save_section("itp", {"target": name})

    def _load_section(self, name: str) -> dict:
        return self._load_settings().get(name, {})

    def _save_section(self, name: str, section: dict) -> None:
        data = self._load_settings()
        data[name] = section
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
