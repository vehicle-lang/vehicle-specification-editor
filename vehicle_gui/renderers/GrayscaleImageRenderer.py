from typing import Optional

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import QLabel, QWidget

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
        pixels = np.ascontiguousarray(_grey_levels(data))
        height, width = pixels.shape
        image = QImage(pixels.data, width, height, width, QImage.Format.Format_Grayscale8).copy()
        scale = max(1, self.DISPLAY_HEIGHT // max(height, 1))
        self._label.setPixmap(
            QPixmap.fromImage(image).scaled(
                width * scale, height * scale, transformMode=Qt.TransformationMode.FastTransformation
            )
        )
        self._label.setToolTip(f"Values from {data.min():.6g} to {data.max():.6g}")


def _grey_levels(data: np.ndarray) -> np.ndarray:
    """Values from 0 to 1 as black to white (or 0 to 255, if any is above 1)."""
    scale = 255.0 if data.max(initial=0.0) <= 1.0 else 1.0
    return np.clip(np.rint(data * scale), 0, 255).astype(np.uint8)
