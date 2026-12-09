from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from vehicle_gui.theme.stylesheet import mono_font
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.result.ResultCard import CentredMessage, ResultCard
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.wording import timed_out, undecided_reason


class UndecidedCard(ResultCard):
    """
    A property the solver couldn't decide: why, and what to try. A timeout
    suggests a longer limit; a failure shows what the solver said.
    """

    verify_requested = pyqtSignal()
    longer_limit_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self._message = CentredMessage()
        self._message.show_badge(Status.UNDECIDED)
        self._details = QPlainTextEdit()
        self._details.setObjectName("FailureDetails")
        self._details.setReadOnly(True)
        self._details.setFont(mono_font(12))
        self._details.setMaximumHeight(180)
        self._message.extra.addWidget(self._details)
        self._longer = self._message.add_button("Re-verify with a longer limit…")
        self._longer.clicked.connect(self.longer_limit_requested)
        self._again = self._message.add_button("Re-verify")
        self._again.clicked.connect(self.verify_requested)
        self._message.finish_buttons()
        self.verify_buttons += [self._longer, self._again]
        self.body.addWidget(self._message)

    def show_result(self, name: str, result: PropertyResult) -> None:
        self._message.heading.setText(f"{name} is undecided")
        self._message.text.setText(undecided_reason(result, name))
        timeout = timed_out(result)
        self._longer.setVisible(timeout)
        self._again.setVisible(not timeout)
        self._details.setVisible(not timeout and result.failure is not None)
        self._details.setPlainText(str(result.failure) if result.failure is not None else "")
