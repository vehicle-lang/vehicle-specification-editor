"""The prompt that asks an LLM to write a renderer for a type."""

import ast
import inspect
from typing import Optional

import numpy as np

import vehicle_gui.renderers.VariableRenderer as interface
from vehicle_gui.renderers import example_renderer
from vehicle_gui.renderers.rules import sections
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.values import array_text

# An example value longer than this is summarised rather than written out.
MAX_VALUES = 1000


def renderer_prompt(
    description: str,
    type_name: str,
    type_text: str,
    example: Optional[np.ndarray],
    taken_names: list[str],
) -> str:
    """
    Asks for a renderer that draws values of the type as the user describes,
    giving the interface to implement, an example renderer, the rules to
    follow and, if there is one, an example value, e.g. a counter-example.
    """
    what = description.strip() or "Choose the clearest way to show what these values mean."
    type_ = f"`{type_name}`" if type_name == type_text else f"`{type_name}`, which is `{type_text}`"
    context = {"type_text": type_text, "taken_names": ", ".join(taken_names)}
    rules = "\n\n".join(
        f"## {heading}\n\n" + "\n".join(f"- {rule.text.format(**context)}" for rule in section)
        for heading, section in sections().items()
    )
    return f"""\
Write a renderer for the Vehicle specification editor, a PyQt6 desktop application for verifying neural networks. \
A renderer draws the value of a variable from a Vehicle specification, such as a counter-example to a property, \
so that the user can see what it means.

## What to draw

{what}

## The values

The variable has type {type_}. {_values(type_text, example)}

## The interface to implement

```python
{inspect.getsource(interface).strip()}
```

## An example renderer

```python
{example_source()}
```

{rules}
"""


def example_source() -> str:
    """The example renderer's code, without its module's docstring, which is about the application rather than for the LLM."""
    source = inspect.getsource(example_renderer)
    body = ast.parse(source).body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        source = "".join(source.splitlines(keepends=True)[body[0].end_lineno:])
    return source.strip()


def _values(type_text: str, example: Optional[np.ndarray]) -> str:
    shape = example.shape if example is not None else tensor_shape(type_text)
    arrives = (
        f"Its values reach `render` as a numpy array of floats of shape {shape}."
        if shape is not None
        else "Its values reach `render` as a numpy array of floats."
    )
    if example is None:
        return arrives
    if example.size > MAX_VALUES:
        return (
            f"{arrives} For example, a counter-example the verifier found has values from "
            f"{example.min():.6g} to {example.max():.6g}, with mean {example.mean():.6g}."
        )
    return f"{arrives} For example, a counter-example the verifier found:\n\n```\n{array_text(example)}\n```"
