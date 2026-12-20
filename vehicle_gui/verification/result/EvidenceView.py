from typing import Optional

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from vehicle_gui.theme.stylesheet import clear_layout, mono_font
from vehicle_gui.verification.evidence import (
    Evidence, Witness, description, file_name, has_values, quantifier_text, values,
)
from vehicle_gui.verification.result.WitnessButtons import WitnessButtons
from vehicle_gui.verification.result.WitnessView import WitnessView
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class EvidenceView(QWidget):
    """
    The evidence for a property's result. Evidence of one part with values is
    shown as just those values; evidence of several parts, all of which are
    needed together, as a section for each part, headed by its quantifier.
    Shows nothing if no part has values.
    """

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._rendering = rendering
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(12)
        self._shown: Optional[tuple[tuple[Evidence, ...], str]] = None
        self._views: list[tuple[WitnessView, Witness]] = []

    def show_evidence(self, evidence: tuple[Evidence, ...], property_name: str) -> None:
        # Results are shown again many times a second during a run: build only when the evidence changes.
        if self._shown is None or self._shown[0] is not evidence or self._shown[1] != property_name:
            self._shown = (evidence, property_name)
            self._build(evidence, property_name)
        # Each view draws again only if the renderers have changed.
        for view, witness in self._views:
            view.show_witness(witness)

    def _build(self, evidence: tuple[Evidence, ...], property_name: str) -> None:
        clear_layout(self._layout)
        self._views = []
        if len(evidence) == 1:
            witness = values(evidence[0])
            if witness is not None:
                self._layout.addWidget(self._values(witness, file_name(property_name, evidence[0], whole=True)))
        elif has_values(evidence):
            for part in evidence:
                self._layout.addWidget(self._section(part, property_name))

    def _section(self, part: Evidence, property_name: str) -> QWidget:
        section = QFrame()
        section.setObjectName("EvidenceSection")
        section.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        header = QHBoxLayout()
        header.setSpacing(10)
        quantifier = quantifier_text(part)
        if quantifier:
            heading = QLabel(quantifier)
            heading.setObjectName("EvidenceQuantifier")
            heading.setFont(mono_font(14))
            header.addWidget(heading)
        text = QLabel(description(part))
        text.setObjectName("EvidenceDescription")
        header.addWidget(text)
        header.addStretch()

        layout = QVBoxLayout(section)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addLayout(header)
        witness = values(part)
        if witness is not None:
            layout.addWidget(self._values(witness, file_name(property_name, part, whole=False)))
        return section

    def _values(self, witness: Witness, name: str) -> QWidget:
        """The values, with Copy values and Save as…."""
        view = WitnessView(self._rendering)
        self._views.append((view, witness))
        buttons = WitnessButtons()
        buttons.show_witness(witness, name)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(view)
        layout.addWidget(buttons)
        return container
