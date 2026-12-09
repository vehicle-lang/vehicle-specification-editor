import importlib.util
import inspect
import sys
from pathlib import Path

from vehicle_gui.renderers.GrayscaleImageRenderer import GrayscaleImageRenderer
from vehicle_gui.renderers.TextRenderer import TextRenderer
from vehicle_gui.renderers.VariableRenderer import VariableRenderer

_BUILT_IN: list[type[VariableRenderer]] = [TextRenderer, GrayscaleImageRenderer]


class RendererRegistry:
    """
    The renderers there are: the built-in ones, then the user's own from the
    Python files in a folder. A file that can't be loaded is skipped, and
    the reason kept in `load_errors`.
    """

    def __init__(self, folder: Path | None = None):
        self._renderers: dict[str, type[VariableRenderer]] = {}
        self.load_errors: list[str] = []
        for renderer in _BUILT_IN:
            self._add(renderer)
        if folder is not None:
            for file in sorted(folder.glob("*.py")):
                self._load(file)

    def names(self) -> list[str]:
        return list(self._renderers)

    def names_for(self, type_text: str) -> list[str]:
        """The renderers that can draw values of the type."""
        return [name for name, renderer in self._renderers.items() if _supports(renderer, type_text)]

    def create(self, name: str) -> VariableRenderer:
        """A new instance of the named renderer, or of the text renderer if there isn't one."""
        return self._renderers.get(name, TextRenderer)()

    def _add(self, renderer: type[VariableRenderer]) -> None:
        self._renderers.setdefault(renderer.name(), renderer)

    def _load(self, file: Path) -> None:
        try:
            spec = importlib.util.spec_from_file_location(f"vehicle_gui_renderers.{file.stem}", file)
            assert spec is not None and spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for _, member in inspect.getmembers(module, inspect.isclass):
                if issubclass(member, VariableRenderer) and not inspect.isabstract(member):
                    self._add(member)
        except Exception as error:
            message = f"Couldn't load the renderers in {file}: {error}"
            print(message, file=sys.stderr)
            self.load_errors.append(message)


def _supports(renderer: type[VariableRenderer], type_text: str) -> bool:
    try:
        return renderer.supports_variable_type(type_text) is None
    except Exception:
        return False
