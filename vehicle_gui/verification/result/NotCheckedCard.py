from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from vehicle_gui.verification.result.ResultCard import CentredMessage, ResultCard
from vehicle_gui.verification.Status import Status


class NotCheckedCard(ResultCard):
    """A property that hasn't been checked: what Verify does, and a button to do it."""

    verify_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self._message = CentredMessage()
        self._message.show_badge(Status.NOT_CHECKED)
        self._message.heading.setText("Not checked yet")
        verify = self._message.add_button("Verify", primary=True)
        verify.clicked.connect(self.verify_requested)
        self.verify_buttons.append(verify)
        self._message.finish_buttons()
        self.body.addWidget(self._message)

    def show_property(self, name: str) -> None:
        self._message.text.setText(f"<b>Verify</b> proves or disproves {name}.")
