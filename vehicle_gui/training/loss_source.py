import ast
from fractions import Fraction
from pathlib import Path
from typing import Mapping

import black
from vehicle_lang.loss import load_ast
from vehicle_lang.loss._python import PythonTranslation
from vehicle_lang.typing import CustomDifferentiableLogic, LossMode

from vehicle_gui.project.ResourceChoices import ParameterValue


def loss_source(path: Path, logic: str, values: Mapping[str, ParameterValue]) -> str:
    """
    The Python that `vehicle_lang.loss` generates to train against the saved
    specification with the named logic, as `PythonTranslation.compile_program`
    writes it out, but without running it. The parameters given values have
    them inlined; the rest stay arguments of the loss functions. Raises
    VehicleError if Vehicle can't compile it, and ValueError if a value isn't
    a boolean or a number.

    The same source serves every backend: the operations it calls on
    `__vehicle__` are bound to PyTorch's or TensorFlow's when it is run, which
    is why no backend, and so neither library, is needed here.
    """
    parameters = {name: parameter_value(text) for name, text in values.items()}
    program = load_ast(path, mode=LossMode.Training, target=CustomDifferentiableLogic(logic), parameters=parameters)
    # Translating only builds a syntax tree; the backend's operations are needed to run it, not to write it.
    module = PythonTranslation(builtins=None).translate_program(program)  # type: ignore[arg-type]
    return black.format_str(ast.unparse(module), mode=black.Mode())


def parameter_value(text: ParameterValue) -> bool | int | Fraction:
    """
    A parameter's value as written, as `load_ast` takes it: a boolean or an
    exact number, e.g. "true", "3", "0.25" or "1/4". Raises ValueError otherwise.
    """
    text = text.strip()
    if text.lower() in ("true", "false"):
        return text.lower() == "true"
    try:
        number = Fraction(text)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"{text!r} isn't a boolean or a number.") from None
    return number.numerator if number.denominator == 1 else number
