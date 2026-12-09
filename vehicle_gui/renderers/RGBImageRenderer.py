from typing import Optional

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QLabel, QWidget

from vehicle_gui.renderers.pixels import enlarged, levels
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.VariableRenderer import VariableRenderer


class RGBImageRenderer(VariableRenderer):
    """
    A colour image: a tensor of red, green and blue values, with the colours
    first ([3, height, width], as in PyTorch) or last ([height, width, 3]).
    """

    DISPLAY_HEIGHT = 168

    @staticmethod
    def name() -> str:
        return "RGB Image"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        shape = tensor_shape(variable_type)
        if shape is None or len(shape) != 3 or 3 not in (shape[0], shape[2]):
            return "Can only draw tensors of three colours, e.g. Tensor Real [3, 32, 32] or Tensor Real [32, 32, 3]"
        return None

    def __init__(self):
        self._label = QLabel()
        self._label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)

    @property
    def widget(self) -> QWidget:
        return self._label

    def render(self, data: np.ndarray) -> None:
        channels_last = data if data.shape[0] != 3 else np.moveaxis(data, 0, -1)
        pixels = np.ascontiguousarray(levels(channels_last))
        height, width, _ = pixels.shape
        image = QImage(pixels.data, width, height, 3 * width, QImage.Format.Format_RGB888).copy()
        self._label.setPixmap(enlarged(image, self.DISPLAY_HEIGHT))
        self._label.setToolTip(f"Values from {data.min():.6g} to {data.max():.6g}")
