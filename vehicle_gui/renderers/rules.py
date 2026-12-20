"""
The rules for a renderer the user creates with an LLM, each written once:
as text for the prompt (`renderer_prompt.py`) and, where it can be told from
the code, as a check that warns when pasted code breaks it (`candidate.py`).
The prompt's example renderer must follow them all, which a test checks.

A rule's text may use `{type_text}`, the type the renderer is for, and
`{taken_names}`, the names of the renderers there are already.
"""

import ast
import re
import sys
from dataclasses import dataclass
from typing import Callable, Iterator, Optional

from vehicle_gui.renderers.AcasXuRenderer import AcasXuRenderer
from vehicle_gui.renderers.GrayscaleImageRenderer import GrayscaleImageRenderer
from vehicle_gui.renderers.RGBImageRenderer import RGBImageRenderer
from vehicle_gui.theme.Colors import Colors

MAX_HEIGHT = 320
"""The tallest a renderer's widget should be, in pixels, so that a counter-example of several variables fits on screen."""

BOX_WIDTH = 700
"""
About how wide the box a renderer draws in is, on the Verify page in a
window of its default size; it is wider or narrower as the window is
resized. A test measures it.
"""

BUILT_IN_HEIGHTS = (GrayscaleImageRenderer.DISPLAY_HEIGHT, RGBImageRenderer.DISPLAY_HEIGHT, AcasXuRenderer.HEIGHT)
"""How tall the built-in renderers' pictures are."""

PALETTE = [
    ("Background", Colors.SURFACE),
    ("Background of a picture, e.g. a plot's area", Colors.CANVAS),
    ("Text", Colors.TEXT),
    ("Secondary text, e.g. labels and notes", Colors.TEXT_SECONDARY),
    ("Lines and axes", Colors.EDGE),
    ("Borders and grid lines", Colors.BORDER),
    ("The main colour, e.g. for bars and highlights", Colors.ACCENT),
    ("A lighter shade of the main colour", Colors.RUNNING),
    ("Something bad, e.g. a failure or a danger", Colors.FAILS),
    ("Something good, e.g. what holds or is safe", Colors.HOLDS),
    ("Something neutral or not relevant", Colors.UNDECIDED),
]
"""The application's colours a renderer may use, each with what for."""


@dataclass(frozen=True)
class Breach:
    """Where code breaks a rule, and how."""

    line: int
    what: str
    """E.g. "a `while` loop"."""


Check = Callable[[ast.Module], Iterator[Breach]]


@dataclass(frozen=True)
class Rule:
    section: str
    """The heading the rule is listed under in the prompt."""
    text: str
    check: Optional[Check] = None
    """Where code breaks the rule, if that can be told from the code; None if it can't."""


@dataclass(frozen=True)
class RuleBreach:
    """A rule that pasted code breaks, and where."""

    rule: Rule
    breach: Breach

    def __str__(self) -> str:
        return f"Line {self.breach.line}: {self.breach.what}. The rule: {self.rule.text}"


# The checks


def _calls(tree: ast.Module) -> Iterator[tuple[ast.Call, str]]:
    """Every call, with the name of what is called, e.g. "setFixedHeight" for `self.setFixedHeight(40)`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            function = node.func
            name = function.id if isinstance(function, ast.Name) else function.attr if isinstance(function, ast.Attribute) else ""
            yield node, name


def _imported(tree: ast.Module) -> Iterator[tuple[ast.stmt, str]]:
    """Every module imported, e.g. "PyQt6.QtCore" for `from PyQt6.QtCore import Qt`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node, alias.name
        elif isinstance(node, ast.ImportFrom):
            yield node, "." * node.level + (node.module or "")


def _imports_only_what_is_allowed(tree: ast.Module) -> Iterator[Breach]:
    for node, module in _imported(tree):
        top = module.split(".")[0]
        if module == "vehicle_gui" and isinstance(node, ast.ImportFrom):
            others = [alias.name for alias in node.names if alias.name != "VariableRenderer"]
            if others:
                yield Breach(node.lineno, f"an import of {', '.join(others)} from vehicle_gui")
        elif not (top in sys.stdlib_module_names or top in ("numpy", "PyQt6")):
            yield Breach(node.lineno, f"an import of {module}")


_IO_MODULES = {"subprocess", "socket", "urllib", "http", "ftplib", "smtplib", "shutil"}
"""Modules of the standard library for files, the network and processes: others are against the rule on imports."""


def _uses_no_files_network_or_processes(tree: ast.Module) -> Iterator[Breach]:
    for node, module in _imported(tree):
        if module.split(".")[0] in _IO_MODULES:
            yield Breach(node.lineno, f"an import of {module}")
    for call, name in _calls(tree):
        if name == "open" and isinstance(call.func, ast.Name):
            yield Breach(call.lineno, "a call to open")


def _no_while_loops(tree: ast.Module) -> Iterator[Breach]:
    for node in ast.walk(tree):
        if isinstance(node, ast.While):
            yield Breach(node.lineno, "a `while` loop")


_WAITING_MODULES = {"threading", "multiprocessing", "concurrent", "asyncio"}
_WAITING_CALLS = {"sleep", "QThread", "QThreadPool", "QDialog", "QMessageBox", "QFileDialog", "QInputDialog", "show", "exec"}


def _no_threads_waiting_or_windows(tree: ast.Module) -> Iterator[Breach]:
    for node, module in _imported(tree):
        if module.split(".")[0] in _WAITING_MODULES:
            yield Breach(node.lineno, f"an import of {module}")
    for call, name in _calls(tree):
        if name in _WAITING_CALLS:
            yield Breach(call.lineno, f"a call to {name}")


def _timers_have_a_parent(tree: ast.Module) -> Iterator[Breach]:
    for call, name in _calls(tree):
        if name == "QTimer" and not call.args and not call.keywords:
            yield Breach(call.lineno, "a QTimer without a parent")


_SIZE_CALLS = {"setFixedHeight": 0, "setMinimumHeight": 0, "setFixedSize": 1, "setMinimumSize": 1, "resize": 1}
"""Calls that set a widget's height, with which of their arguments is the height."""


def _height_at_most_the_maximum(tree: ast.Module) -> Iterator[Breach]:
    def too_tall(node: ast.AST) -> Optional[int]:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and node.value > MAX_HEIGHT:
            return node.value
        return None

    for call, name in _calls(tree):
        index = _SIZE_CALLS.get(name)
        if index is not None and len(call.args) > index and (height := too_tall(call.args[index])) is not None:
            yield Breach(call.lineno, f"a height of {height} pixels")
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and (height := too_tall(node.value)) is not None:
            if any(isinstance(target, ast.Name) and "HEIGHT" in target.id.upper() for target in node.targets):
                yield Breach(node.lineno, f"a height of {height} pixels")


_HEX_COLOUR = re.compile(r"#[0-9A-Fa-f]{6}\b")


def _colours_from_the_palette(tree: ast.Module) -> Iterator[Breach]:
    palette = {colour.upper() for _, colour in PALETTE}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for colour in _HEX_COLOUR.findall(node.value):
                if colour.upper() not in palette:
                    yield Breach(node.lineno, f"the colour {colour}, which isn't one of the application's")
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute) and node.value.attr == "GlobalColor":
            yield Breach(node.lineno, f"Qt's colour {node.attr}, which isn't one of the application's")


# The rules

_low, _high = min(BUILT_IN_HEIGHTS), max(BUILT_IN_HEIGHTS)
_palette = "\n".join(f"  - {use}: `{colour}`" for use, colour in PALETTE)

RULES = [
    Rule("Size", (
        f"The widget is shown in a box about {BOX_WIDTH} pixels wide, which is wider or narrower as the window "
        "is resized. Let it take the width it is given (`QSizePolicy.Policy.Expanding`) rather than fixing its width."
    )),
    Rule("Size", (
        f"Give it a fixed height that suits what it draws, at most {MAX_HEIGHT} pixels. "
        f"The built-in renderers' pictures are {_low} to {_high} pixels tall."
    ), _height_at_most_the_maximum),
    Rule("Size", (
        "Draw with `QPainter`'s lines, shapes and text, which stay sharp on high-resolution screens. "
        "To show values as pixels, enlarge the image a whole number of times without smoothing "
        "(`Qt.TransformationMode.FastTransformation`), so that each value stays a sharp square."
    )),
    Rule("Size", (
        "If there are too many values to draw each one legibly, e.g. thousands of bars, "
        "downsample them or draw a summary, and say so in the picture."
    )),
    Rule("Values to expect", (
        "Values may be outside the range the picture is designed for, e.g. normalised values where raw ones are "
        "expected, or the reverse, and counter-examples are often at the extremes. Keep what is drawn inside the "
        "widget by clamping it, and show visibly that a value was clamped."
    )),
    Rule("Values to expect", "Guard every division by a range or a total that could be zero, e.g. when all the values are the same."),
    Rule("Values to expect", (
        "`render` and painting must not fail for any values of the right shape, including all zeros, "
        "very large values and negative values."
    )),
    Rule("Keeping it quick", (
        "Don't use `while` loops. Loop only over the array's indices or a fixed range, never over a count "
        "computed from the values, e.g. `range(int(x[0]))`."
    ), _no_while_loops),
    Rule("Keeping it quick", (
        "Work out everything to draw in `render` and keep it on the widget. `paintEvent` only draws it, "
        "as Qt calls it often."
    )),
    Rule("Keeping it quick", (
        "Don't use threads or `time.sleep`, open dialogs or other windows, or call `show()` or `exec()`: "
        "the application places the widget itself."
    ), _no_threads_waiting_or_windows),
    Rule("Keeping it quick", (
        "Animation is fine: drive it with a `QTimer` whose parent is the widget, so that it stops when the "
        "widget is deleted, and keep each step quick."
    ), _timers_have_a_parent),
    Rule("Making it readable", "Label what is drawn, with units where the values have them."),
    Rule("Making it readable", "Make the exact values available as well as the picture: in a tooltip, or in a small table beside it."),
    Rule("Colours", (
        f"Use only the application's colours, so that the renderer matches the built-in renderers:\n{_palette}"
    ), _colours_from_the_palette),
    Rule("Rules", "Reply with a single Python file in one ```python block, and nothing else."),
    Rule("Rules", "Define exactly one subclass of `VariableRenderer`, imported with `from vehicle_gui import VariableRenderer`."),
    Rule("Rules", "`name()` returns a short name describing the picture, which isn't one of these: {taken_names}."),
    Rule("Rules", (
        '`supports_variable_type` must return None for "{type_text}", and a short reason for types it can\'t '
        "draw. Types are given as text, as written in the specification."
    )),
    Rule("Rules", "Import only the Python standard library, numpy and PyQt6.", _imports_only_what_is_allowed),
    Rule("Rules", "Create the widget in `__init__` and draw the value in `render`."),
    Rule("Rules", "Don't read or write files, use the network or start processes.", _uses_no_files_network_or_processes),
]


def sections() -> dict[str, list[Rule]]:
    """The rules under each heading, in the order the prompt lists them."""
    grouped: dict[str, list[Rule]] = {}
    for rule in RULES:
        grouped.setdefault(rule.section, []).append(rule)
    return grouped


def breaches(source: str) -> list[RuleBreach]:
    """Where the code breaks the rules that can be checked, in the order of its lines; none if it can't be parsed."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    found = [RuleBreach(rule, breach) for rule in RULES if rule.check is not None for breach in rule.check(tree)]
    return sorted(found, key=lambda found: found.breach.line)
