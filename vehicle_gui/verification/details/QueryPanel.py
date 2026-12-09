from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTabBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.theme.stylesheet import link, mono_font, set_style_property
from vehicle_gui.verification.details.QueryStatus import QueryStatus
from vehicle_gui.verification.details.solver_answer import decimal, grouped
from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.StatusStyle import format_duration


class QueryPanel(QFrame):
    """
    The chosen query: the file the solver was given (Query), and the values
    it found for the query's variables (Solver answer).
    """

    result_requested = pyqtSignal()  # Show the counter-example in the Result tab.

    QUERY_TAB, ANSWER_TAB = 0, 1
    WIDTH = 400  # At first; the divider beside it can be dragged.

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("QueryPanel")
        self._title = QLabel()
        self._title.setObjectName("QueryPanelTitle")
        self._pill = QLabel()
        self._pill.setObjectName("QueryPill")
        self._time = QLabel()
        self._time.setObjectName("QueryPanelTime")
        title = QHBoxLayout()
        title.setSpacing(8)
        title.addWidget(self._title)
        title.addWidget(self._pill, alignment=Qt.AlignmentFlag.AlignVCenter)
        title.addStretch()
        title.addWidget(self._time)

        self._tabs = QTabBar()
        self._tabs.setObjectName("PropertyTabs")
        self._tabs.setDrawBase(False)
        self._tabs.setExpanding(False)
        self._tabs.setUsesScrollButtons(False)
        self._tabs.addTab("Query")
        self._tabs.addTab("Solver answer")
        self._query = _QueryText()
        self._answer = _SolverAnswer()
        self._answer.result_requested.connect(self.result_requested)
        self._pages = QStackedWidget()
        self._pages.addWidget(self._query)
        self._pages.addWidget(self._answer)
        self._tabs.currentChanged.connect(self._pages.setCurrentIndex)

        top = QVBoxLayout()
        top.setContentsMargins(16, 14, 16, 0)
        top.setSpacing(8)
        top.addLayout(title)
        top.addWidget(self._tabs)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top)
        layout.addWidget(self._pages, 1)

    def show_query(
        self,
        query_id: int,
        status: QueryStatus,
        run: Optional[QueryRun],
        file: Optional[Path],
        shown_as_counter_example: bool,
    ) -> None:
        self._title.setText(f"Query {query_id}")
        self._pill.setText(status.label)
        set_style_property(self._pill, "status", status.name)
        self._time.setText(format_duration(run.elapsed()) if run is not None else "")
        self._query.show_file(file)
        self._answer.show_answer(status, run, shown_as_counter_example)


class _QueryText(QWidget):
    """A query file, with line numbers; Copy and Open in external editor."""

    def __init__(self):
        super().__init__()
        self._file: Optional[Path] = None
        self._text = CodeEditor()
        self._text.setObjectName("QueryText")
        self._text.setReadOnly(True)
        self._text.setFont(mono_font(13))
        self._missing = QLabel("The query file isn't in the cache. Verify the property to write it again.")
        self._missing.setObjectName("ResultText")
        self._missing.setWordWrap(True)
        self._missing.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        copy = QPushButton("Copy")
        copy.setProperty("variant", "secondary")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self._text.toPlainText()))
        open_ = QPushButton("Open in external editor")
        open_.setProperty("variant", "secondary")
        open_.clicked.connect(self._open)
        self._buttons = QWidget()
        buttons = QHBoxLayout(self._buttons)
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(8)
        buttons.addWidget(copy)
        buttons.addWidget(open_)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(10)
        layout.addWidget(self._missing)
        layout.addWidget(self._text, 1)
        layout.addWidget(self._buttons)

    def show_file(self, file: Optional[Path]) -> None:
        if file == self._file:
            return
        self._file = file
        try:
            text = file.read_text(encoding="utf-8") if file is not None else None
        except OSError:
            text = None
        self._text.setPlainText(text or "")
        for widget in (self._text, self._buttons):
            widget.setVisible(text is not None)
        self._missing.setVisible(text is None)

    def _open(self) -> None:
        if self._file is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._file)))


class _SolverAnswer(QWidget):
    """The values the solver found for the query's variables, in the network's own units."""

    result_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._message = QLabel()
        self._message.setObjectName("ResultText")
        self._message.setWordWrap(True)
        # At the top when it is all there is, rather than in the middle of the empty space.
        self._message.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._link = QLabel(link("result", "Shown as counter-example #1 in your variables →"))
        self._link.linkActivated.connect(lambda _href: self.result_requested.emit())
        self._filter = QLineEdit()
        self._filter.setObjectName("AnswerFilter")
        self._filter.setPlaceholderText("Filter variables")
        self._filter.setClearButtonEnabled(True)
        self._filter.textChanged.connect(self._apply_filter)
        self._values = QTreeWidget()
        self._values.setObjectName("AnswerValues")
        self._values.setHeaderLabels(["Variable", "Value"])
        self._values.setRootIsDecorated(False)
        self._values.setUniformRowHeights(True)
        self._values.setColumnWidth(0, 150)
        self._values.setFont(mono_font(13))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(10)
        layout.addWidget(self._message)
        layout.addWidget(self._link)
        layout.addWidget(self._filter)
        layout.addWidget(self._values, 1)
        self._shown: Optional[tuple] = None

    def show_answer(self, status: QueryStatus, run: Optional[QueryRun], shown_as_counter_example: bool) -> None:
        assignment = run.assignment if run is not None else None
        shown = (status, id(assignment), shown_as_counter_example)
        if shown == self._shown:
            return
        self._shown = shown
        self._message.setText(_answer_text(status, run))
        self._message.setVisible(not assignment)
        self._link.setVisible(bool(assignment) and shown_as_counter_example)
        self._filter.setVisible(bool(assignment))
        self._values.setVisible(bool(assignment))
        self._values.clear()
        if not assignment:
            return
        for group, values in grouped(assignment).items():
            heading = QTreeWidgetItem(self._values, [f"{group} ({len(values)})", ""])
            heading.setFirstColumnSpanned(True)
            heading.setFlags(Qt.ItemFlag.ItemIsEnabled)
            font = heading.font(0)
            font.setBold(True)
            heading.setFont(0, font)
            for name, value in values:
                item = QTreeWidgetItem(self._values, [name, decimal(value)])
                item.setToolTip(1, str(value))
                item.setData(0, Qt.ItemDataRole.UserRole, group)
        self._apply_filter(self._filter.text())

    def _apply_filter(self, text: str) -> None:
        text = text.strip().lower()
        for row in range(self._values.topLevelItemCount()):
            item = self._values.topLevelItem(row)
            is_heading = item.data(0, Qt.ItemDataRole.UserRole) is None
            item.setHidden(bool(text) and not is_heading and text not in item.text(0).lower())


def _answer_text(status: QueryStatus, run: Optional[QueryRun]) -> str:
    match status:
        case QueryStatus.UNSATISFIABLE:
            return "Unsatisfiable: no values of the variables satisfy this query."
        case QueryStatus.SATISFIABLE:
            return "Satisfiable, but the solver didn't give the values it found."
        case QueryStatus.SOLVING:
            return "Solving…"
        case QueryStatus.QUEUED:
            return "Waiting for the queries before it."
        case QueryStatus.TIMED_OUT | QueryStatus.FAILED:
            return str(run.failure) if run is not None and run.failure is not None else status.label
        case QueryStatus.NOT_NEEDED:
            return "Not needed: the property was decided by the queries before it."
        case QueryStatus.NOT_RUN:
            return "Not run: verification ended before this query."
        case _:
            return "Not checked yet. Verify the property to run its queries."
