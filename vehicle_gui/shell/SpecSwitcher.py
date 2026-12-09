from collections import Counter
from pathlib import Path
from typing import Callable, Iterable, Optional

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QPushButton, QWidget, QWidgetAction

from vehicle_gui.shell.RecentSpecButton import RecentSpecButton
from vehicle_gui.theme.stylesheet import set_style_property
from vehicle_gui.verification.Status import Status

UNTITLED = "Untitled.vcl"


class SpecSwitcher(QPushButton):
    """
    The open specification's name, which opens a menu for switching to a
    recent specification, or for making, opening or saving one.
    """

    recent_spec_chosen = pyqtSignal(Path)

    def __init__(
        self,
        recent_specs: Callable[[], Iterable[Path]],
        file_actions: Iterable[QAction],
        last_results: Callable[[Path], Optional[Counter[Status]]],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("SpecSwitcher")
        self.setToolTip("Switch specification")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._recent_specs = recent_specs
        self._file_actions = list(file_actions)
        self._last_results = last_results
        self._current: Optional[Path] = None

        self._name = QLabel(UNTITLED)
        self._name.setObjectName("SpecSwitcherName")
        arrow = QLabel("▾")
        arrow.setObjectName("SpecSwitcherArrow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)
        for label in (self._name, arrow):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            layout.addWidget(label)
        self._update_size()

        self.clicked.connect(self._show_menu)

    def set_current_spec(self, path: Optional[Path]) -> None:
        self._current = path.resolve() if path else None
        self._name.setText(path.name if path else UNTITLED)
        self._update_size()

    def _update_size(self) -> None:
        self.setFixedSize(self.layout().sizeHint())

    def _show_menu(self) -> None:
        menu = self._build_menu()
        set_style_property(self, "open", True)
        menu.exec(self.mapToGlobal(QPoint(-4, self.height() + 4)))
        set_style_property(self, "open", False)

    def _build_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setMinimumWidth(400)
        # Lets the menu's rounded corners show.
        menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        paths = list(self._recent_specs())
        if paths:
            heading = QLabel("RECENT")
            heading.setObjectName("MenuHeading")
            self._add_widget(menu, heading)
            for path in paths:
                button = RecentSpecButton(path, current=path == self._current, last_results=self._last_results(path))
                button.clicked.connect(lambda _checked, path=path: self._choose(menu, path))
                self._add_widget(menu, button)
            menu.addSeparator()
        menu.addActions(self._file_actions)
        return menu

    def _choose(self, menu: QMenu, path: Path) -> None:
        menu.close()
        self.recent_spec_chosen.emit(path)

    @staticmethod
    def _add_widget(menu: QMenu, widget: QWidget) -> None:
        action = QWidgetAction(menu)
        action.setDefaultWidget(widget)
        menu.addAction(action)
