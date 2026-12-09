from typing import Optional

import numpy as np
from PyQt6.QtWidgets import QWidget

from vehicle_gui.renderers.bar_chart import Bar, BarChart, vector_problem
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.VariableRenderer import VariableRenderer


class LogitsRenderer(VariableRenderer):
    """
    A classifier's raw scores, one bar per class from zero, with the
    highest picked out, and the probability softmax gives each.
    """

    @staticmethod
    def name() -> str:
        return "Logits"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        return vector_problem(tensor_shape(variable_type))

    def __init__(self):
        self._chart = BarChart()

    @property
    def widget(self) -> QWidget:
        return self._chart

    def render(self, data: np.ndarray) -> None:
        probabilities = softmax(data)
        top = int(np.argmax(data))
        bars = [
            Bar(str(index), float(value), f"{value:.4g} · {probabilities[index]:.0%}", highlighted=index == top)
            for index, value in enumerate(data)
        ]
        note = f"Highest: class {top}, {probabilities[top]:.1%} after softmax"
        self._chart.show_bars(bars, float(data.min()), float(data.max()), note)


def softmax(scores: np.ndarray) -> np.ndarray:
    exponentials = np.exp(scores - scores.max())
    return exponentials / exponentials.sum()
