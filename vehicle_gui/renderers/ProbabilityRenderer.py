from typing import Optional

import numpy as np
from PyQt6.QtWidgets import QWidget

from vehicle_gui.renderers.bar_chart import Bar, BarChart, vector_problem
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.VariableRenderer import VariableRenderer

# How far from 1 the values may sum before the note says so.
_TOLERANCE = 1e-3


class ProbabilityRenderer(VariableRenderer):
    """
    A probability for each class, as bars on a scale from 0 to 1, with the
    most likely picked out. Says so if the values aren't a distribution.
    """

    @staticmethod
    def name() -> str:
        return "Probability Distribution"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        return vector_problem(tensor_shape(variable_type))

    def __init__(self):
        self._chart = BarChart()

    @property
    def widget(self) -> QWidget:
        return self._chart

    def render(self, data: np.ndarray) -> None:
        top = int(np.argmax(data))
        bars = [Bar(str(index), float(value), f"{value:.1%}", highlighted=index == top) for index, value in enumerate(data)]
        self._chart.show_bars(bars, float(min(data.min(), 0.0)), float(max(data.max(), 1.0)), _note(data, top))


def _note(data: np.ndarray, top: int) -> str:
    note = f"Most likely: class {top}, {data[top]:.1%}"
    total = float(data.sum())
    if (data < 0).any():
        return note + " · some values are negative, so these aren't probabilities"
    if abs(total - 1.0) > _TOLERANCE:
        return note + f" · these sum to {total:.4g}, not 1"
    return note
