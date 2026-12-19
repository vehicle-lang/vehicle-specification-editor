from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap


class ReadOnlyBanner(QFrame):
    """Warns that the loss function is shown only to be checked, and says how to train with it."""

    TEXT = (
        "<b>For inspection only.</b> "
        f'<span style="color:{Colors.WARNING_TEXT_SECONDARY}">'
        "This is the Python that Vehicle generates for the loss function, shown so you can check that "
        "it looks reasonable. It can't be edited or run here. To train a network with it, load the "
        "specification in your own Python training code with the vehicle_lang module, e.g. "
        "<b>vehicle_lang.training.load_loss_functions(path, backend=PyTorchBackend())</b>."
        "</span>"
    )

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("OutOfDateBanner")  # The same warning style.
        warning = QLabel()
        warning.setPixmap(pixmap("warning", 18, Colors.WARNING_TEXT, 2.0))
        text = QLabel(self.TEXT)
        text.setObjectName("OutOfDateText")
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)
        layout.addWidget(warning)
        layout.addWidget(text, 1)
