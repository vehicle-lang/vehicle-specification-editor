from abc import ABC, abstractmethod
from typing import Optional

import numpy as np
from PyQt6.QtWidgets import QWidget


class VariableRenderer(ABC):
    """
    Draws the value of a variable, e.g. a counter-example's input as an image.

    Write your own by subclassing this (`from vehicle_gui import VariableRenderer`)
    in a Python file in `~/.vehicle/GUI/renderers/`; it is then offered for
    every type it says it supports. One instance draws one value.
    """

    @staticmethod
    @abstractmethod
    def name() -> str:
        """The name shown to the user, e.g. "Grayscale Image"."""

    @staticmethod
    @abstractmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        """
        None if this renderer can draw values of the type, written as in the
        specification (e.g. "Tensor Real [28, 28]"); otherwise why not.
        """

    @property
    @abstractmethod
    def widget(self) -> QWidget:
        """The widget the value is drawn in."""

    @abstractmethod
    def render(self, data: np.ndarray) -> None:
        """Draws the value, a float array of the type's shape, in `widget`."""
