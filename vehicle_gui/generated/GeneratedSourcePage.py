from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QShowEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QStackedWidget, QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.components.SideSplitter import SideSplitter
from vehicle_gui.generated.CodeView import CodeView
from vehicle_gui.generated.LoadingMessage import LoadingMessage
from vehicle_gui.generated.SourceCache import SourceCache, SourceResult
from vehicle_gui.generated.SourceGenerator import SourceGenerator
from vehicle_gui.generated.SourceKey import SourceKey


@dataclass(frozen=True)
class SourceWording:
    """What a page of generated source calls things."""

    nothing: str  # E.g. "No loss function to show".
    nothing_text: str  # When it will appear.
    loading: str  # E.g. "Generating the loss function".
    loading_text: str  # What Vehicle is doing meanwhile.
    failure: str  # E.g. "Vehicle couldn't generate the loss function".
    card_title: str  # E.g. "Generated loss function".


class GeneratedSourcePage(QStackedWidget):
    """
    A page of source that Vehicle generates from the saved specification,
    to read, with what to generate it with chosen in a card at the right.

    Generating takes Vehicle a moment, so it is done in the background, only
    while the page is showing, and only for a saved text and choice it hasn't
    been generated for already this session.

    Subclasses say what to generate, in `_key`, and call `_refresh` when
    their choice changes.
    """

    source_changed = pyqtSignal(object)  # Optional[str]: the source shown, or None while there is none.

    def __init__(
        self,
        wording: SourceWording,
        view: CodeView,
        side: Card,
        banner: Optional[QWidget] = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._path: Optional[Path] = None
        self._summary: Optional[SpecificationSummary] = None
        self._source: Optional[str] = None
        self._wording = wording
        self._cache = SourceCache()
        self._generator = SourceGenerator(self)

        self._nothing = _Message()
        self._nothing.show_text(wording.nothing, wording.nothing_text)
        self._view = view
        self._loading = LoadingMessage(wording.loading, wording.loading_text)
        self._failure = _Message()
        self._body = QStackedWidget()
        for widget in (self._view, self._loading, self._failure):
            self._body.addWidget(widget)
        self._details = QLabel("from the saved specification")
        self._details.setObjectName("EditorDetails")

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        if banner is not None:
            layout.addWidget(banner)
        splitter = SideSplitter(
            _card(wording.card_title, self._details, self._body), _side_panel(side), 330,
            side_minimum=260, main_minimum=360, handle_width=12, side_share=0.3,
        )
        layout.addWidget(splitter, 1)
        self._content = content
        self.addWidget(self._nothing)
        self.addWidget(content)

        self._generator.finished.connect(self._on_generated)
        self._refresh()

    @property
    def source(self) -> Optional[str]:
        """The source shown, if any."""
        return self._source

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        """The saved specification, and its declarations, or None if it doesn't type-check."""
        self._path = path
        self._summary = summary
        self._refresh()

    def stop(self) -> None:
        """Stops generating, e.g. as the window closes."""
        self._generator.stop()
        self._loading.stop()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._refresh()

    def _key(self, path: Path, summary: SpecificationSummary) -> Optional[SourceKey]:
        """
        What to generate from the saved specification, as chosen, or None if
        nothing can be. Raises OSError if the specification can't be read.
        """
        raise NotImplementedError

    def _set_details(self, text: str) -> None:
        """The note beside the card's title."""
        self._details.setText(text)

    def _refresh(self) -> None:
        key = self._wanted()
        if key is None:
            self.stop()
            self._set_source(None)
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
            self._set_source(None)
            self._body.setCurrentWidget(self._loading)
            self._loading.start()
            self._generator.generate(key)

    def _wanted(self) -> Optional[SourceKey]:
        if self._path is None or self._summary is None:
            return None
        try:
            return self._key(self._path, self._summary)
        except OSError:
            return None  # E.g. deleted since it was saved.

    def _on_generated(self, key: SourceKey, result: SourceResult) -> None:
        self._cache.put(key, result)
        if key == self._wanted():
            self._show_result(result)

    def _show_result(self, result: SourceResult) -> None:
        self._loading.stop()
        self._set_source(result.source)
        if result.source is not None:
            self._view.show_source(result.source)
            self._body.setCurrentWidget(self._view)
        else:
            self._failure.show_text(self._wording.failure, result.error or "")
            self._body.setCurrentWidget(self._failure)

    def _set_source(self, source: Optional[str]) -> None:
        if source != self._source:
            self._source = source
            self.source_changed.emit(source)


def _card(title_text: str, details: QLabel, body: QWidget) -> QFrame:
    """The source in a card like the editor's."""
    title = QLabel(title_text)
    title.setObjectName("EditorTitle")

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


def _side_panel(card: Card) -> QScrollArea:
    """The card choosing what to generate with, at the right, like the Spec page's."""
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


class _Message(QWidget):
    """Why there is no source to show."""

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
