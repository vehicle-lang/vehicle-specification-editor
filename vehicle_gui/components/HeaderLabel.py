
from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import Qt

class HeaderLabel(QLabel):
    """A QLabel with a larger font size, used for section headers in the UI."""
    def __init__(self, text: str):
        super().__init__(text)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft)
        font = self.font()
        font.setPointSize(14)
        self.setFont(font)