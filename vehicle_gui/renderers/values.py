"""Witness values as numpy arrays and as text."""

import numpy as np
from vehicle_lang.common.compiler._haskell.data import DenseTensor, tensor_values
from vehicle_lang.verification import WitnessValue

from vehicle_gui.verification.evidence import Witness


def to_array(tensor: DenseTensor) -> np.ndarray:
    """The tensor's exact values as floats, in its shape."""
    return np.array([float(element) for element in tensor_values(tensor)], dtype=float).reshape(tuple(tensor.shape))


def array_text(array: np.ndarray, line_width: int = 80) -> str:
    """Every value, in brackets as numpy writes arrays, wrapping lines longer than `line_width`."""
    return np.array2string(
        array, max_line_width=line_width, threshold=array.size + 1, formatter={"float_kind": _decimal}
    )


def value_text(value: WitnessValue) -> str:
    """A tensor as an array of decimals, or a record as one line per field."""
    if isinstance(value, dict):
        return "\n".join(f"{field} = {value_text(tensor)}" for field, tensor in value.items())
    return array_text(to_array(value))


def witness_text(witness: Witness) -> str:
    """Every variable's value, one `name = value` per variable."""
    return "\n".join(f"{name} = {value_text(variable.value)}" for name, variable in witness.items())


def witness_json(witness: Witness) -> dict:
    """The values as nested lists of numbers, to save as JSON."""

    def plain(value: WitnessValue):
        if isinstance(value, dict):
            return {field: plain(tensor) for field, tensor in value.items()}
        return to_array(value).tolist()

    return {name: plain(variable.value) for name, variable in witness.items()}


def _decimal(number: float) -> str:
    return f"{number:.6g}"
