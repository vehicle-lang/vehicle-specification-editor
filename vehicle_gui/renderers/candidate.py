"""
Checking a renderer the user has pasted in, e.g. from an LLM, before it is
installed: that it loads, is a new renderer, can draw the type it is for,
and draws values of that type without failing; and where it breaks the
rules the prompt gave, which is reported but doesn't stop it being installed.
"""

import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Iterator, Optional

import numpy as np
from PyQt6.QtWidgets import QWidget

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.VariableRenderer import VariableRenderer
from vehicle_gui.renderers.loading import load_renderers, traceback_in
from vehicle_gui.renderers.rules import RuleBreach, breaches
from vehicle_gui.renderers.type_shapes import tensor_shape

FILENAME = "<new renderer>"
"""What the pasted code is called in tracebacks."""

_FENCED = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)


@dataclass(frozen=True)
class Sample:
    """A value to try drawing, and how to describe it."""

    description: str
    value: np.ndarray


@dataclass(frozen=True)
class Passed:
    renderer: type[VariableRenderer]
    source: str
    """The code, as it should be saved."""
    breaches: tuple[RuleBreach, ...] = ()
    """Where it breaks the prompt's rules."""


@dataclass(frozen=True)
class Failed:
    check: str
    """What was being checked, e.g. "Drawing all zeros"."""
    details: str
    """Why it failed, e.g. a traceback."""
    breaches: tuple[RuleBreach, ...] = ()
    """Where it breaks the prompt's rules, which may be why it failed."""


def code_in(reply: str) -> str:
    """The code in a reply pasted from an LLM: its first fenced block if it has one, otherwise all of it."""
    fenced = _FENCED.search(reply)
    return (fenced.group(1) if fenced else reply).strip() + "\n"


def samples_for(type_text: str, example: Optional[np.ndarray]) -> list[Sample]:
    """
    Values of the type to try drawing: the example, e.g. a counter-example,
    then some that are typical of edge cases. None if the type's shape can't be told.
    """
    shape = example.shape if example is not None else tensor_shape(type_text)
    if shape is None:
        return []
    random = np.random.default_rng(0)
    return ([Sample("the counter-example", example)] if example is not None else []) + [
        Sample("all zeros", np.zeros(shape)),
        Sample("random values from 0 to 1", random.uniform(0, 1, shape)),
        Sample("random values from -1000 to 1000", random.uniform(-1000, 1000, shape)),
    ]


def check_candidate(reply: str, type_text: str, samples: list[Sample], registry: RendererRegistry) -> Passed | Failed:
    """
    Whether the code in the reply is a new renderer that draws the samples,
    of the type, without failing; and where it breaks the prompt's rules.
    """
    source = code_in(reply)
    return replace(_run(source, type_text, samples, registry), breaches=tuple(breaches(source)))


def _run(source: str, type_text: str, samples: list[Sample], registry: RendererRegistry) -> Passed | Failed:
    if not source.strip():
        return Failed("Finding the code", "There is no code.")

    try:
        renderers = load_renderers(source, FILENAME)
    except Exception as error:
        return Failed("Running the code", traceback_in(FILENAME, error))
    if len(renderers) != 1:
        found = ", ".join(renderer.__name__ for renderer in renderers) or "none"
        return Failed("Finding the renderer", f"The code must define exactly one subclass of VariableRenderer; found {found}.")
    [renderer] = renderers

    try:
        name = renderer.name()
        unsupported = renderer.supports_variable_type(type_text)
    except Exception as error:
        return Failed("Asking the renderer its name and the types it draws", traceback_in(FILENAME, error))
    if not isinstance(name, str) or not name.strip():
        return Failed("Checking its name", f"name() must return the renderer's name, not {name!r}.")
    if name in registry.names():
        return Failed("Checking its name", f"There is already a renderer called {name!r}: name() must return a new name.")
    if unsupported is not None:
        return Failed(
            f"Checking that it can draw {type_text}",
            f"supports_variable_type({type_text!r}) must return None, but returned {unsupported!r}.",
        )

    for sample in samples:
        try:
            draw(renderer, sample.value)
        except Exception as error:
            return Failed(f"Drawing {sample.description}", traceback_in(FILENAME, error))
    return Passed(renderer, source)


def problems_for_llm(result: Passed | Failed) -> str:
    """What is wrong with the renderer, put to the LLM that wrote it, asking it to put it right."""
    parts = []
    if isinstance(result, Failed):
        parts.append(f"The renderer failed this check: {result.check}.\n\n{result.details}")
    if result.breaches:
        listed = "\n".join(f"- {found}" for found in result.breaches)
        parts.append(f"It breaks these of the rules I gave you:\n\n{listed}")
    parts.append("Please fix this, and reply with the whole corrected file in one ```python block, and nothing else.")
    return "\n\n".join(parts)


def draw(renderer: type[VariableRenderer], value: np.ndarray) -> QWidget:
    """
    A new instance of the renderer's widget, with the value drawn in it, painted
    once so that errors in painting are raised here rather than when it is shown.
    """
    instance = renderer()
    instance.render(value)
    widget = instance.widget
    if not isinstance(widget, QWidget):
        raise TypeError(f"The renderer's widget must be a QWidget, not {type(widget).__name__}.")
    with _errors_in_qt() as errors:
        widget.grab()
    if errors:
        raise errors[0]
    return widget


@contextmanager
def _errors_in_qt() -> Iterator[list[BaseException]]:
    """
    The exceptions raised in Python code that Qt calls, e.g. a `paintEvent`:
    PyQt passes them to `sys.excepthook` rather than raising them where Qt was called.
    """
    errors: list[BaseException] = []
    previous = sys.excepthook
    sys.excepthook = lambda _type, error, _traceback: errors.append(error)
    try:
        yield errors
    finally:
        sys.excepthook = previous
