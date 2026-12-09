from typing import Optional

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QLabel, QWidget

from vehicle_gui.renderers.pixels import enlarged, levels
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.VariableRenderer import VariableRenderer


class GrayscaleImageRenderer(VariableRenderer):
    """A two-dimensional tensor as a grayscale image, enlarged so its pixels can be seen."""

    # The image is enlarged by a whole number of times to about this height.
    DISPLAY_HEIGHT = 168

    @staticmethod
    def name() -> str:
        return "Grayscale Image"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        shape = tensor_shape(variable_type)
        if shape is None or len(shape) != 2:
            return "Can only draw tensors with two dimensions, e.g. Tensor Real [28, 28]"
        return None

    def __init__(self):
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

    @property
    def widget(self) -> QWidget:
        return self._label

    def render(self, data: np.ndarray) -> None:
        pixels = np.ascontiguousarray(levels(data))
        height, width = pixels.shape
        image = QImage(pixels.data, width, height, width, QImage.Format.Format_Grayscale8).copy()
        self._label.setPixmap(enlarged(image, self.DISPLAY_HEIGHT))
        self._label.setToolTip(f"Values from {data.min():.6g} to {data.max():.6g}")

