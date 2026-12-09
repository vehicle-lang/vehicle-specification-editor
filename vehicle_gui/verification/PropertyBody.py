from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QStackedWidget, QTabBar, QVBoxLayout, QWidget


class PropertyBody(QFrame):
    """
    The card under the chosen property's header: the Result and Details tabs
    along its top, and the page of the chosen tab beneath them.
    """

    tab_changed = pyqtSignal(int)

    RESULT_TAB, DETAILS_TAB = 0, 1
    _DETAILS_HINT = "How the solver checks this property: the queries it is asked"
    _NO_DETAILS_HINT = "Choose one of its sub-properties to see how it is checked"

    def __init__(self, result: QWidget, details: QWidget, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("PropertyBody")
        self._tabs = QTabBar()
        self._tabs.setObjectName("PropertyTabs")
        self._tabs.setDrawBase(False)
        self._tabs.setExpanding(False)
        self._tabs.setUsesScrollButtons(False)
        self._tabs.addTab("Result")
        self._tabs.addTab("Verification details")
        self._tabs.setTabToolTip(self.DETAILS_TAB, self._DETAILS_HINT)
        tab_row = QFrame()
        tab_row.setObjectName("PropertyTabRow")
        tab_layout = QHBoxLayout(tab_row)
        tab_layout.setContentsMargins(8, 0, 8, 0)
        tab_layout.addWidget(self._tabs)
        tab_layout.addStretch()

        self._pages = QStackedWidget()
        self._pages.addWidget(result)
        self._pages.addWidget(details)
        self._tabs.currentChanged.connect(self._on_tab_changed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(tab_row)
        layout.addWidget(self._pages, 1)

    @property
    def tab(self) -> int:
        return self._tabs.currentIndex()

    def show_tab(self, index: int) -> None:
        self._tabs.setCurrentIndex(index)

    def set_details_enabled(self, enabled: bool) -> None:
        """Whether there are details to show: a group has none, its sub-properties do."""
        self._tabs.setTabEnabled(self.DETAILS_TAB, enabled)
        self._tabs.setTabToolTip(self.DETAILS_TAB, self._DETAILS_HINT if enabled else self._NO_DETAILS_HINT)
        if not enabled:
            self.show_tab(self.RESULT_TAB)

    def _on_tab_changed(self, index: int) -> None:
        self._pages.setCurrentIndex(index)
        self.tab_changed.emit(index)
