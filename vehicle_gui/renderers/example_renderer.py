"""
The example renderer given to an LLM in the prompt for a new renderer
(`renderer_prompt.py`), as its source. It follows the prompt's rules
(`rules.py`), which a test checks, so it imports nothing of the
application's but `VariableRenderer`, and writes its colour out rather
than taking it from the theme. It isn't one of the renderers offered.
"""

import re
from typing import Optional

import numpy as np
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QSizePolicy, QWidget

from vehicle_gui import VariableRenderer

ACCENT = "#2F6FEB"


class HeatStrip(VariableRenderer):
    """A vector as a strip of cells, more strongly coloured for larger values, with the exact values in a tooltip."""

    @staticmethod
    def name() -> str:
        return "Heat Strip"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        if re.fullmatch(r"Tensor Real \[\d+\]", variable_type.strip()) is None:
            return "Can only draw a vector, e.g. Tensor Real [10]"
        return None

    def __init__(self):
        self._strip = _Strip()

    @property
    def widget(self) -> QWidget:
        return self._strip

    def render(self, data: np.ndarray) -> None:
        # Everything to draw is worked out here: paintEvent only draws it.
        low, high = float(data.min()), float(data.max())
        levels = np.zeros(data.shape) if high == low else (data - low) / (high - low)
        self._strip.show_levels([float(level) for level in levels])
        self._strip.setToolTip("\n".join(f"[{index}] {value:.6g}" for index, value in enumerate(data)))


class _Strip(QWidget):
    HEIGHT = 40

    def __init__(self):
        super().__init__()
        self._levels: list[float] = []
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self.HEIGHT)

    def show_levels(self, levels: list[float]) -> None:
        self._levels = levels
        self.update()

    def paintEvent(self, event) -> None:
        if not self._levels:
            return
        painter = QPainter(self)
        width = self.width() / len(self._levels)
        for index, level in enumerate(self._levels):
            colour = QColor(ACCENT)
            colour.setAlphaF(0.1 + 0.9 * level)
            painter.fillRect(QRectF(index * width, 0, width, self.height()), colour)
        painter.end()
