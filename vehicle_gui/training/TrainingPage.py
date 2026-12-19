from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QShowEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QStackedWidget, QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.components.SideSplitter import SideSplitter
from vehicle_gui.logics.LogicSelector import LogicSelector
from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.training.LoadingMessage import LoadingMessage
from vehicle_gui.training.LossCache import LossCache, LossResult
from vehicle_gui.training.LossGenerator import LossGenerator
from vehicle_gui.training.LossKey import LossKey
from vehicle_gui.training.PythonView import PythonView
from vehicle_gui.training.ReadOnlyBanner import ReadOnlyBanner


class TrainingPage(QStackedWidget):
    """
    The Training page: the Python loss function Vehicle generates from the
    saved specification, to read, under a warning that training happens in
    Python, not here.

    Generating it takes Vehicle a moment, so it is done in the background,
    only while the page is showing, and only for a saved text and logic it
    hasn't been generated for already this session.

    The logic, and values for its parameters, are chosen beside it; values
    left out become arguments of the loss function.
    """

    logic_choice_changed = pyqtSignal(object)  # LogicChoice

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("TrainingPage")
        self._path: Optional[Path] = None
        self._summary: Optional[SpecificationSummary] = None
        self._cache = LossCache()
        self._generator = LossGenerator(self)

        self._nothing = _Message()
        self._nothing.show_text(
            "No loss function to show",
            "The loss function appears here once the specification is saved and type-checks.",
        )
        self._logic = LogicSelector(required=False, if_empty="An argument of the loss function if left empty")
        self._view = PythonView()
        self._loading = LoadingMessage()
        self._failure = _Message()
        self._body = QStackedWidget()
        for widget in (self._view, self._loading, self._failure):
            self._body.addWidget(widget)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addWidget(ReadOnlyBanner())
        splitter = SideSplitter(
            _card(self._body), _side_panel(self._logic), 330,
            side_minimum=260, main_minimum=360, handle_width=12, side_share=0.3,
        )
        layout.addWidget(splitter, 1)
        self._content = content
        self.addWidget(self._nothing)
        self.addWidget(content)

        self._logic.choice_changed.connect(self._on_logic_chosen)
        self._generator.finished.connect(self._on_generated)
        self._refresh()

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        """The saved specification, and its declarations, or None if it doesn't type-check."""
        self._path = path
        self._summary = summary
        self._logic.show_logics(summary.logics if summary is not None else [])
        self._refresh()

    def show_logic_choice(self, choice: LogicChoice) -> None:
        """The logic and values chosen for the specification before, e.g. as saved with it."""
        self._logic.show_choice(choice)
        self._refresh()

    def stop(self) -> None:
        """Stops generating, e.g. as the window closes."""
        self._generator.stop()
        self._loading.stop()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._refresh()

    def _refresh(self) -> None:
        key = self._wanted()
        if key is None:
            self.stop()
            self.setCurrentWidget(self._nothing)
            return
        self.setCurrentWidget(self._content)
        if not self.isVisible():
            return
        result = self._cache.get(key)
        if result is not None:
            self._generator.stop()
            self._show_result(result)
        elif self._generator.generating != key:
            self._body.setCurrentWidget(self._loading)
            self._loading.start()
            self._generator.generate(key)

    def _wanted(self) -> Optional[LossKey]:
        """The loss function to show: for the saved specification and the logic chosen."""
        logic = self._logic.logic()
        if self._path is None or self._summary is None or logic is None:
            return None
        try:
            return LossKey.of(self._path, logic.name, self._logic.choice.values_for(logic))
        except OSError:
            return None  # E.g. deleted since it was saved.

    def _on_logic_chosen(self, choice: LogicChoice) -> None:
        self.logic_choice_changed.emit(choice)
        self._refresh()

    def _on_generated(self, key: LossKey, result: LossResult) -> None:
        self._cache.put(key, result)
        if key == self._wanted():
            self._show_result(result)

    def _show_result(self, result: LossResult) -> None:
        self._loading.stop()
        if result.source is not None:
            self._view.show_source(result.source)
            self._body.setCurrentWidget(self._view)
        else:
            self._failure.show_text("Vehicle couldn't generate the loss function", result.error or "")
            self._body.setCurrentWidget(self._failure)


def _card(body: QWidget) -> QFrame:
    """The source in a card like the editor's."""
    title = QLabel("Generated loss function")
    title.setObjectName("EditorTitle")
    details = QLabel("from the saved specification")
    details.setObjectName("EditorDetails")

    header = QFrame()
    header.setObjectName("EditorHeader")
    header.setFixedHeight(36)
    row = QHBoxLayout(header)
    row.setContentsMargins(12, 0, 12, 0)
    row.setSpacing(8)
    row.addWidget(title)
    row.addWidget(details)
    row.addStretch()

    card = QFrame()
    card.setObjectName("EditorPane")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(1, 1, 1, 1)
    layout.setSpacing(0)
    layout.addWidget(header)
    layout.addWidget(body, 1)
    return card


def _side_panel(selector: LogicSelector) -> QScrollArea:
    """The logic to generate the loss function with, in a card at the right, like the Spec page's."""
    card = Card("Logic", help_text=_LOGIC_HELP)
    card.body.addWidget(selector)

    content = QWidget()
    content.setObjectName("SidePanelContent")
    column = QVBoxLayout(content)
    column.setContentsMargins(0, 0, 0, 0)
    column.addWidget(card)
    column.addStretch()

    panel = QScrollArea()
    panel.setObjectName("SidePanel")
    panel.setWidgetResizable(True)
    panel.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    panel.setWidget(content)
    return panel


_LOGIC_HELP = (
    "The differentiable logic that turns the properties into a loss: Vehicle's built-in logics and any "
    "declared in the specification. In Python, pass the same one to load_specification, e.g. "
    "logic=CustomDifferentiableLogic(\"QLLAdditive\", qllTemperature=1).\n\n"
    "A parameter given a value here is fixed in the loss function. One left empty becomes an argument "
    "of the loss function, so its value can change during training."
)


class _Message(QWidget):
    """Why there is no loss function to show."""

    def __init__(self):
        super().__init__()
        self._title = QLabel()
        self._title.setObjectName("EmptyStateTitle")
        self._text = QLabel()
        self._text.setObjectName("EmptyStateText")
        self._text.setTextFormat(Qt.TextFormat.PlainText)  # Vehicle's errors may contain "<".
        self._text.setWordWrap(True)
        self._text.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._text.setMaximumWidth(640)
        self._text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(self._title, alignment=Qt.AlignmentFlag.AlignHCenter)
        # Not added with an alignment, which would stop the wrapped text growing to fit its lines.
        text_row = QHBoxLayout()
        text_row.addStretch()
        text_row.addWidget(self._text, 1)
        text_row.addStretch()
        layout.addLayout(text_row)
        layout.addStretch()

    def show_text(self, title: str, text: str) -> None:
        self._title.setText(title)
        self._text.setText(text)
