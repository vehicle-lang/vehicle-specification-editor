import shlex
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QEventLoop, QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QHideEvent, QKeyEvent
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabBar,
    QVBoxLayout,
    QWidget,
)

from vehicle_gui.project.solvers import found_solvers
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.theme.stylesheet import link, mono_font

# The longest time limit that can be entered, in seconds.
_MAX_TIMEOUT = 7 * 24 * 60 * 60


class SettingsPopover(QFrame):
    """
    The specification's verify settings, in a popover under the Verify ▾
    button: the solver, the time limit and extra arguments for the solver.
    Search will have a tab of its own. Clicking outside it cancels.
    """

    finished = pyqtSignal(object)  # The settings, or None if cancelled.

    WIDTH = 400

    def __init__(self, parent: QWidget, settings: VerifySettings, file_name: str, accept_text: str = "Save"):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        # The window is see-through, so that the panel's rounded corners show.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(self.WIDTH)
        self._result: Optional[VerifySettings] = None
        self._choosing = False  # A file dialog is open, for which the popover is hidden.
        self._done = False

        self._solver = _SolverField(self)
        self._solver.set_solver(settings.solver)
        self._timeout = QSpinBox()
        self._timeout.setObjectName("SettingsTimeout")
        self._timeout.setRange(0, _MAX_TIMEOUT)
        self._timeout.setSpecialValueText("No limit")
        self._timeout.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self._timeout.setFixedWidth(110)
        self._timeout.setValue(settings.timeout or 0)
        self._arguments = QLineEdit(shlex.join(settings.solver_args))
        self._arguments.setFont(mono_font(12))
        self._problem = QLabel()
        self._problem.setObjectName("SettingsProblem")
        self._problem.setWordWrap(True)
        self._problem.hide()
        self._solver.changed.connect(self._show_placeholder)
        self._solver.choose_requested.connect(self._choose_solver)
        self._show_placeholder()

        panel = QFrame()
        panel.setObjectName("SettingsPopover")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._tabs(file_name))
        layout.addWidget(self._form())
        layout.addWidget(self._footer(accept_text))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(panel)

    # Building

    def _tabs(self, file_name: str) -> QWidget:
        tabs = QTabBar()
        tabs.setObjectName("PropertyTabs")
        tabs.setDrawBase(False)
        tabs.setExpanding(False)
        tabs.addTab("Verify")
        tabs.addTab("Search")
        tabs.setTabEnabled(1, False)
        tabs.setTabToolTip(1, "Search isn't available yet")
        saved_with = QLabel(f"Saved with {file_name}")
        saved_with.setObjectName("SettingsHint")
        row = QFrame()
        row.setObjectName("SettingsTabRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(10, 0, 16, 0)
        layout.addWidget(tabs)
        layout.addStretch()
        layout.addWidget(saved_with)
        return row

    def _form(self) -> QWidget:
        timeout_row = QHBoxLayout()
        timeout_row.setSpacing(8)
        timeout_row.addWidget(self._timeout)
        seconds = QLabel("seconds")
        seconds.setObjectName("SettingsHint")
        timeout_row.addWidget(seconds)
        timeout_row.addStretch()

        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)
        layout.addLayout(_field("Solver", self._solver))
        layout.addLayout(_field(
            "Time limit", timeout_row,
            "For each solver call. A property the solver can't finish in time is marked undecided.",
        ))
        layout.addLayout(_field("Extra arguments", self._arguments))
        layout.addWidget(self._problem)
        return form

    def _footer(self, accept_text: str) -> QWidget:
        reset = QLabel(link("reset", "Reset to defaults"))
        reset.setObjectName("SettingsReset")
        reset.linkActivated.connect(lambda _href: self._reset())
        cancel = QPushButton("Cancel")
        cancel.setProperty("variant", "secondary")
        cancel.clicked.connect(lambda: self._finish(None))
        accept = QPushButton(accept_text)
        accept.setProperty("variant", "primary")
        accept.setDefault(True)
        accept.clicked.connect(self._accept)
        footer = QFrame()
        footer.setObjectName("SettingsFooter")
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        layout.addWidget(reset)
        layout.addStretch()
        layout.addWidget(cancel)
        layout.addWidget(accept)
        return footer

    # Showing

    def edit(self, anchor: QWidget) -> Optional[VerifySettings]:
        """Shows the popover under the anchor until it is saved or cancelled; returns the settings, or None."""
        self._place(anchor)
        loop = QEventLoop()
        self.finished.connect(lambda _settings: loop.quit())
        self.show()
        self._solver.setFocus()
        loop.exec()
        return self._result

    def _place(self, anchor: QWidget) -> None:
        """Below the anchor, left edges together, and on the screen."""
        self.adjustSize()
        corner = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        position = QPoint(corner)
        screen = (QGuiApplication.screenAt(corner) or anchor.screen()).availableGeometry()
        position.setX(max(screen.left() + 8, min(position.x(), screen.right() - self.width() - 8)))
        self.move(position)

    # Editing

    def _show_placeholder(self) -> None:
        solver = self._solver.solver()
        self._arguments.setPlaceholderText(f"Passed to {solver.name if solver else 'the solver'} as written")

    def _choose_solver(self) -> None:
        # Hidden meanwhile: a popover closes when another window takes the mouse.
        self._choosing = True
        self.hide()
        chosen, _ = QFileDialog.getOpenFileName(self.parentWidget(), "Choose a solver", "", "All Files (*)")
        self._choosing = False
        if chosen:
            self._solver.set_solver(Path(chosen))
        self.show()

    def _reset(self) -> None:
        defaults = default_settings()
        self._solver.set_solver(defaults.solver)
        self._timeout.setValue(defaults.timeout or 0)
        self._arguments.setText(shlex.join(defaults.solver_args))
        self._problem.hide()

    def _accept(self) -> None:
        solver = self._solver.solver()
        if solver is None:
            return self._show_problem("Choose a solver.")
        if not solver.is_file():
            return self._show_problem(f"The solver isn't there: {solver}")
        try:
            arguments = tuple(shlex.split(self._arguments.text()))
        except ValueError as error:
            return self._show_problem(f"The extra arguments can't be read: {error}.")
        self._finish(VerifySettings(solver=solver, timeout=self._timeout.value() or None, solver_args=arguments))

    def _show_problem(self, text: str) -> None:
        self._problem.setText(text)
        self._problem.show()
        self.adjustSize()

    def _finish(self, settings: Optional[VerifySettings]) -> None:
        if self._done:
            return
        self._done = True
        self._result = settings
        self.hide()
        self.finished.emit(settings)

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if not self._choosing:
            self._finish(self._result)  # Clicked outside, or Escape: cancelled.

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._accept()
        else:
            super().keyPressEvent(event)


def default_settings() -> VerifySettings:
    """The first solver found on the PATH, with no time limit and no extra arguments."""
    found = found_solvers()
    return VerifySettings(solver=found[0] if found else None)


class _SolverField(QWidget):
    """The solvers found on the PATH, and any chosen file, with a link to choose another."""

    changed = pyqtSignal()
    choose_requested = pyqtSignal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self._found = found_solvers()
        self._combo = QComboBox()
        self._combo.setCursor(Qt.CursorShape.PointingHandCursor)
        for path in self._found:
            self._add(path)
        self._hint = QLabel()
        self._hint.setObjectName("SettingsHint")
        self._hint.linkActivated.connect(lambda _href: self.choose_requested.emit())
        self._combo.currentIndexChanged.connect(lambda _index: self._update())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._combo)
        layout.addWidget(self._hint)
        self.setFocusProxy(self._combo)
        self._update()

    def solver(self) -> Optional[Path]:
        return self._combo.currentData()

    def set_solver(self, path: Optional[Path]) -> None:
        if path is None:
            self._update()
            return
        index = self._combo.findData(path)
        if index < 0:
            self._add(path)
            index = self._combo.count() - 1
        self._combo.setCurrentIndex(index)
        self._update()

    def _add(self, path: Path) -> None:
        # Checked once, when added: a solver saved with the settings may since have gone.
        missing = not path.is_file()
        self._combo.addItem(f"{path.name} (not found)" if missing else path.name, path)
        self._combo.setItemData(self._combo.count() - 1, str(path), Qt.ItemDataRole.ToolTipRole)

    def _update(self) -> None:
        solver = self.solver()
        missing = solver is not None and not solver.is_file()
        if solver is None:
            where = "None found on your PATH" if not self._found else "None chosen"
            self._hint.setText(f"{where} · {link('choose', 'Choose one…')}")
        elif missing:
            others = " · or pick one found on your PATH above" if self._found else ""
            self._hint.setText(f"Not found at {solver.parent}{others} · {link('choose', 'Choose another…')}")
        else:
            where = "Found on your PATH" if solver in self._found else f"Chosen from {solver.parent}"
            self._hint.setText(f"{where} · {link('choose', 'Choose another…')}")
        self._hint.setProperty("problem", missing)
        self._hint.style().unpolish(self._hint)
        self._hint.style().polish(self._hint)
        self._combo.setToolTip(str(solver) if solver else "")
        self.changed.emit()


def _field(label: str, field, hint: Optional[str] = None) -> QVBoxLayout:
    column = QVBoxLayout()
    column.setSpacing(6)
    name = QLabel(label)
    name.setObjectName("SettingsLabel")
    column.addWidget(name)
    if isinstance(field, QWidget):
        column.addWidget(field)
    else:
        column.addLayout(field)
    if hint:
        text = QLabel(hint)
        text.setObjectName("SettingsHint")
        text.setWordWrap(True)
        column.addWidget(text)
    return column
