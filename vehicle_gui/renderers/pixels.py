"""Turning values into pixels, for the image renderers."""

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap


def levels(data: np.ndarray) -> np.ndarray:
    """Values from 0 to 1 as levels from 0 to 255 (or 0 to 255 as they are, if any is above 1)."""
    scale = 255.0 if data.max(initial=0.0) <= 1.0 else 1.0
    return np.clip(np.rint(data * scale), 0, 255).astype(np.uint8)


def enlarged(image: QImage, height: int) -> QPixmap:
    """The image enlarged by a whole number of times to about `height`, keeping its pixels sharp."""
    scale = max(1, height // max(image.height(), 1))
    return QPixmap.fromImage(image).scaled(
        image.width() * scale, image.height() * scale, transformMode=Qt.TransformationMode.FastTransformation
    )
