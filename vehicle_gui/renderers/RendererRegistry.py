import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QFile, QObject, pyqtSignal

from vehicle_gui.renderers.AcasXuRenderer import AcasXuRenderer
from vehicle_gui.renderers.GrayscaleImageRenderer import GrayscaleImageRenderer
from vehicle_gui.renderers.LogitsRenderer import LogitsRenderer
from vehicle_gui.renderers.ProbabilityRenderer import ProbabilityRenderer
from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.renderers.RGBImageRenderer import RGBImageRenderer
from vehicle_gui.renderers.TextRenderer import TextRenderer
from vehicle_gui.renderers.loading import load_renderers
from vehicle_gui.renderers.VariableRenderer import VariableRenderer

_BUILT_IN: list[type[VariableRenderer]] = [
    TextRenderer,
    GrayscaleImageRenderer,
    RGBImageRenderer,
    LogitsRenderer,
    ProbabilityRenderer,
    AcasXuRenderer,
]


@dataclass(frozen=True)
class _Registered:
    renderer: type[VariableRenderer]
    file: Optional[Path]
    """The file it was loaded from, if it is the user's own; None if it is built in."""


@dataclass(frozen=True)
class LoadError:
    """A file of the user's renderers that couldn't be loaded, and why."""

    file: Path
    reason: str

    def __str__(self) -> str:
        return f"Couldn't load the renderers in {self.file}: {self.reason}"


class RendererRegistry(QObject):
    """
    The renderers there are: the built-in ones, then the user's own from the
    Python files in a folder, and those the user creates while the
    application runs, which are saved there. A file that can't be loaded is
    skipped, and the reason kept in `load_errors`. The user's own files,
    loaded or not, can be removed, which moves them to the trash.
    """

    changed = pyqtSignal()
    """A renderer was added or removed."""

    def __init__(self, folder: Path | None = None, parent: QObject | None = None):
        super().__init__(parent)
        self._folder = folder
        self._renderers: dict[str, _Registered] = {}
        self.load_errors: list[LoadError] = []
        for renderer in _BUILT_IN:
            self._add(renderer, None)
        if folder is not None:
            for file in sorted(folder.glob("*.py")):
                self._load(file)

    @property
    def folder(self) -> Optional[Path]:
        """Where the user's own renderers are kept."""
        return self._folder

    def names(self) -> list[str]:
        return list(self._renderers)

    def options_for(self, type_text: str) -> list[RendererOption]:
        """Every renderer, each with why it can't draw values of the type if it can't."""
        return [
            RendererOption(name, _unsupported(entry.renderer, type_text), custom=entry.file is not None)
            for name, entry in self._renderers.items()
        ]

    def custom_files(self) -> dict[Path, list[str]]:
        """The files of the user's own renderers, each with the names of the renderers it defines."""
        files: dict[Path, list[str]] = {}
        for name, entry in self._renderers.items():
            if entry.file is not None:
                files.setdefault(entry.file, []).append(name)
        return files

    def names_for(self, type_text: str) -> list[str]:
        """The renderers that can draw values of the type."""
        return [option.name for option in self.options_for(type_text) if option.available]

    def create(self, name: str) -> VariableRenderer:
        """A new instance of the named renderer, or of the text renderer if there isn't one."""
        entry = self._renderers.get(name)
        return entry.renderer() if entry is not None else TextRenderer()

    def install(self, renderer: type[VariableRenderer], source: str) -> Path:
        """
        Adds a renderer the user has just written, saving its source in the
        folder so that it is loaded again next time; returns the file.
        """
        if self._folder is None:
            raise ValueError("There is no folder to save renderers in.")
        if renderer.name() in self._renderers:
            raise ValueError(f"There is already a renderer called {renderer.name()}.")
        file = _new_file(self._folder, renderer.name())
        file.write_text(source)
        self._add(renderer, file)
        self.changed.emit()
        return file

    def remove_file(self, file: Path) -> None:
        """
        Removes the user's renderers defined in the file, or its error if it
        couldn't be loaded, moving it to the trash. Raises OSError if it
        can't be moved, and then removes nothing.
        """
        move_to_trash(file)
        self._renderers = {name: entry for name, entry in self._renderers.items() if entry.file != file}
        self.load_errors = [error for error in self.load_errors if error.file != file]
        self.changed.emit()

    def _add(self, renderer: type[VariableRenderer], file: Optional[Path]) -> None:
        self._renderers.setdefault(renderer.name(), _Registered(renderer, file))

    def _load(self, file: Path) -> None:
        try:
            for renderer in load_renderers(file.read_text(), str(file)):
                self._add(renderer, file)
        except Exception as error:
            problem = LoadError(file, str(error))
            print(problem, file=sys.stderr)
            self.load_errors.append(problem)


def move_to_trash(file: Path) -> None:
    """Moves the file to the system's trash, from where the user can get it back; raises OSError if it can't."""
    moved, _ = QFile.moveToTrash(str(file))
    if not moved:
        raise OSError(f"Couldn't move {file} to the trash.")


def _unsupported(renderer: type[VariableRenderer], type_text: str) -> Optional[str]:
    """Why the renderer can't draw values of the type, or None if it can."""
    try:
        return renderer.supports_variable_type(type_text)
    except Exception as error:
        return f"Couldn't tell whether it can draw this type: {error}"


def _new_file(folder: Path, name: str) -> Path:
    """A file in the folder, named after the renderer, that doesn't exist yet."""
    stem = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "renderer"
    file, number = folder / f"{stem}.py", 2
    while file.exists():
        file, number = folder / f"{stem}_{number}.py", number + 1
    return file
