from abc import ABC, abstractmethod
from PyQt6.QtWidgets import QWidget, QLabel, QTextEdit
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt
import numpy as np
import importlib.util
import inspect
import re
from typing import List, Optional, Type
from pathlib import Path
from vehicle_gui.settings import RENDERERS_DIR

"""
This file lives at the top level as users should be able to import this and write their own renderers
without needing to know about the internal structure of the GUI components.
"""

######################################
## Abstract interface for Renderers ##
######################################

class VariableRenderer(ABC):

    @staticmethod
    @abstractmethod
    def name(self) -> str:
        """The name of the renderer to display to the user."""
        ...

    @staticmethod
    @abstractmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        """Returns an error message if this renderer cannot render a variable of the given type."""
        ...
    
    @property
    @abstractmethod
    def widget(self):
        """Subclasses must provide a widget property."""
        ...
    
    @abstractmethod
    def render(self, data: np.ndarray):
        """Render the given data in the internal widget."""
        ...



#######################
## Builtin renderers ##
#######################


class TextRenderer(VariableRenderer):
    
    @staticmethod
    def name() -> str:
        return "Text"
    
    @staticmethod
    def supports_variable_type(_variable_type: str) -> Optional[str]:
        # All variables can be rendered as text
        return None

    """Renderer for text data."""
    def __init__(self):
        self._widget = QTextEdit()
        self._widget.setReadOnly(True)

    def render(self, data: np.ndarray):
        with np.printoptions(precision=3, threshold=20, suppress=True):
            string_rept = str(data)
            self.widget.setText(string_rept)

    @property
    def widget(self) -> QWidget:
        return self._widget
    

class GSImageRenderer(VariableRenderer):
    # Constant for maximum display height
    MAX_DISPLAY_HEIGHT = 300

    @staticmethod
    def name() -> str:
        return "Grayscale Image"
    
    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        dimensions = re.fullmatch(r"Tensor \w+ \[(.*)\]", variable_type.strip())
        if dimensions is None or len(dimensions.group(1).split(",")) != 2:
            return "Can only draw tensors with two dimensions, e.g. Tensor Real [28, 28]"
        return None
    
    def __init__(self):
        self._widget = QLabel()

    def _prepare_pixmap(self, data: np.ndarray) -> QPixmap:
        h, w = data.shape
        qimage = QImage(data.copy().data, w, h, w, QImage.Format_Grayscale8)
        return QPixmap.fromImage(qimage)

    def render(self, data: np.ndarray):
        pixmap = self._prepare_pixmap(data)
        
        # Calculate scale factor based on max display height
        original_height = pixmap.height()
        scale_factor = self.MAX_DISPLAY_HEIGHT / original_height
        scale_factor = max(1.0, scale_factor)  
        scaled_pixmap = pixmap.scaled(
            int(pixmap.width() * scale_factor), 
            int(pixmap.height() * scale_factor),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.widget.setPixmap(scaled_pixmap)

    @property
    def widget(self) -> QWidget:
        return self._widget


    

#############################
## Custom renderer loading ##
#############################

def load_renderer_classes() -> List[Type[VariableRenderer]]:
    """Load renderer class types from a Python file without instantiating them."""
    renderer_classes = [
        TextRenderer,
        GSImageRenderer
    ]
    
    for py_file in RENDERERS_DIR.glob("*.py"):
        try:
            path = Path(py_file)
            spec = importlib.util.spec_from_file_location(path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            for _, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, VariableRenderer) and obj is not VariableRenderer:
                    renderer_classes.append(obj)

        except Exception as e:
            error_msg = f"Error loading renderers from {py_file}: {e}"
            print(error_msg)
            raise RuntimeError(error_msg)

    return renderer_classes
