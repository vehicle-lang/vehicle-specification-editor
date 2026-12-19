from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.theme.stylesheet import code, link
from vehicle_gui.verification.result.ResultCard import ResultCard
from vehicle_gui.verification.result.SubPropertyGrid import SubPropertyGrid
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import STATUS_COLOURS
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name
from vehicle_gui.verification.wording import plural

# The statuses in the legend, in order.
_LEGEND = [Status.HOLDS, Status.FAILS, Status.UNDECIDED, Status.VERIFYING, Status.QUEUED, Status.NOT_CHECKED]
# How many failing sub-properties are named before "and n more".
_NAMED_FAILURES = 12


class GroupCard(ResultCard):
    """
    A property with sub-properties: a square for each, coloured by status,
    with counts, the failing ones by name, and what to do about undecided ones.
    """

    address_chosen = pyqtSignal(object)  # PropertyAddress
    longer_limit_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Sub-properties", parent)
        self._caption = QLabel()
        self._caption.setObjectName("ResultText")
        self._caption.setWordWrap(True)
        self._caption.setTextFormat(Qt.TextFormat.RichText)
        self._grid = SubPropertyGrid()
        self._grid.address_chosen.connect(self.address_chosen)
        self._legend = QLabel()
        self._legend.setObjectName("GroupLegend")

        self._failures_heading = QLabel("Failing sub-properties")
        self._failures_heading.setObjectName("GroupSectionHeading")
        self._failures = QLabel()
        self._failures.setObjectName("GroupFailures")
        self._failures.setWordWrap(True)
        self._failures.linkActivated.connect(self._on_link)

        self._undecided = QFrame()
        self._undecided.setObjectName("GroupUndecided")
        self._undecided_text = QLabel()
        longer = QPushButton("Re-verify with a longer limit…")
        longer.setProperty("variant", "secondary")
        longer.clicked.connect(self.longer_limit_requested)
        self.verify_buttons.append(longer)
        undecided_heading = QLabel("Undecided")
        undecided_heading.setObjectName("GroupSectionHeading")
        undecided_layout = QVBoxLayout(self._undecided)
        undecided_layout.setContentsMargins(12, 10, 12, 10)
        undecided_layout.setSpacing(6)
        undecided_layout.addWidget(undecided_heading)
        row = QHBoxLayout()
        row.addWidget(self._undecided_text)
        row.addStretch()
        row.addWidget(longer)
        undecided_layout.addLayout(row)

        content = QWidget()
        content.setObjectName("GroupContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        for widget in (self._caption, self._grid, self._legend, self._failures_heading, self._failures, self._undecided):
            layout.addWidget(widget)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("GroupScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.addWidget(scroll)
        self._addresses: dict[str, PropertyAddress] = {}

    def show_group(self, results: VerificationResults, name: str) -> None:
        sub_properties = results.sub_properties(name)
        self.set_count(len(sub_properties) or None)
        if not sub_properties:
            self._caption.setText(f"{code(name)}'s sub-properties are listed as Vehicle finds them, once it is verified.")
            for widget in (self._grid, self._legend, self._failures_heading, self._failures, self._undecided):
                widget.hide()
            return

        self._caption.setText("One square per sub-property, in index order. Click one to open it.")
        squares = [(address, results.result(address).status) for address in sub_properties]
        self._grid.show_squares(squares)
        self._grid.show()
        counts = results.group_counts(name)
        self._legend.setText(_legend(counts))
        self._legend.show()

        failing = [address for address, status in squares if status is Status.FAILS]
        self._addresses = {display_name(address): address for address in failing[:_NAMED_FAILURES]}
        links = [link(text, text) for text in self._addresses]
        if len(failing) > _NAMED_FAILURES:
            links.append(f"and {len(failing) - _NAMED_FAILURES} more")
        self._failures.setText("&nbsp;&nbsp; ".join(links))
        self._failures_heading.setVisible(bool(failing))
        self._failures.setVisible(bool(failing))

        undecided = counts[Status.UNDECIDED]
        self._undecided_text.setText(f"{plural(undecided, 'sub-property', 'sub-properties')} couldn't be decided.")
        self._undecided.setVisible(undecided > 0)

    def _on_link(self, text: str) -> None:
        if text in self._addresses:
            self.address_chosen.emit(self._addresses[text])


def _legend(counts) -> str:
    items = []
    for status in _LEGEND:
        if counts[status]:
            colour = STATUS_COLOURS[status].accent if status is not Status.NOT_CHECKED else STATUS_COLOURS[status].background
            items.append(f'<span style="color:{colour}">■</span> {status.label} {counts[status]}')
    return "&nbsp;&nbsp;&nbsp;&nbsp;".join(items)
