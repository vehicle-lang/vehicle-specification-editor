from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget
from vehicle_lang.verification import NoWitnessExists

from vehicle_gui.verification.evidence import has_values
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.result.EvidenceView import EvidenceView
from vehicle_gui.verification.result.ResultCard import ResultCard
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class FailsCard(ResultCard):
    """
    A property that fails: its counter-examples on the left (one, from
    Verify, until Search can find more), and the chosen one on the right:
    a part for each `forall` if it takes several together to make it fail.
    """

    LIST_WIDTH = 230

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__("Counter-examples", parent)
        self._entry = _CounterExampleEntry()

        entries = QFrame()
        entries.setObjectName("CounterExampleList")
        entries.setFixedWidth(self.LIST_WIDTH)
        entries_layout = QVBoxLayout(entries)
        entries_layout.setContentsMargins(12, 12, 12, 12)
        entries_layout.setSpacing(8)
        entries_layout.addWidget(self._entry)
        entries_layout.addStretch()

        self._heading = QLabel("Counter-example #1")
        self._heading.setObjectName("CounterExampleHeading")
        self._caption = QLabel()
        self._caption.setObjectName("ResultText")
        self._caption.setWordWrap(True)
        self._caption.setTextFormat(Qt.TextFormat.RichText)
        self._evidence = EvidenceView(rendering)

        detail_content = QWidget()
        detail_content.setObjectName("CounterExampleDetail")
        detail = QVBoxLayout(detail_content)
        detail.setContentsMargins(16, 16, 16, 16)
        detail.setSpacing(12)
        detail.addWidget(self._heading)
        detail.addWidget(self._caption)
        detail.addWidget(self._evidence)
        detail.addStretch()
        scroll = QScrollArea()
        scroll.setObjectName("CounterExampleScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(detail_content)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(entries)
        row.addWidget(scroll, 1)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.addLayout(row)

    def show_result(self, name: str, property_name: str, result: PropertyResult) -> None:
        """`name` is the property's (or sub-property's) name as rich text; `property_name` the property's."""
        self._entry.show_source(result.solver)
        evidence = result.evidence
        found = has_values(evidence)
        self.set_count(1 if found else 0)
        self._heading.setVisible(found)
        if found and len(evidence) == 1:
            self._caption.setText(f"These values make {name} false.")
        elif found:
            self._caption.setText(f"{name} fails because of all of these together.")
        elif evidence and all(isinstance(part, NoWitnessExists) for part in evidence):
            self._caption.setText(f"{result.solver} proved that nothing makes {name} true.")
        else:
            self._caption.setText(f"{result.solver} found that {name} fails, but didn't give a counter-example.")
        self._evidence.show_evidence(evidence, property_name)
        self._evidence.setVisible(found)


class _CounterExampleEntry(QFrame):
    """A counter-example in the list: where it came from."""

    def __init__(self):
        super().__init__()
        self.setObjectName("CounterExampleEntry")
        self.setProperty("selected", True)
        title = QLabel("#1 · From Verify")
        title.setObjectName("CounterExampleEntryTitle")
        self._source = QLabel()
        self._source.setObjectName("CounterExampleEntrySource")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 9, 10, 9)
        layout.setSpacing(2)
        layout.addWidget(title)
        layout.addWidget(self._source)

    def show_source(self, solver: str) -> None:
        self._source.setText(solver)
