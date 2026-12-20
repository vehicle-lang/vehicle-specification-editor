from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget
from vehicle_lang.verification import QuantifiedVariableAssignment

from vehicle_gui.components.DeclarationHeading import DeclarationHeading
from vehicle_gui.components.RendererField import RendererField
from vehicle_gui.renderers.values import to_array, value_text
from vehicle_gui.theme.stylesheet import clear_layout, mono_font
from vehicle_gui.verification.WitnessRendering import VariableLook, WitnessRendering
from vehicle_gui.verification.evidence import Witness

RENDERER_FIELD_MIN_WIDTH = 180
"""So that the renderer drop-down isn't squeezed to the width of a short renderer name."""


class WitnessView(QWidget):
    """The values of a property's quantified variables, one box per variable, each drawn by its renderer."""

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._rendering = rendering
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(10)
        self._shown: Optional[tuple[Witness, int]] = None

    def show_witness(self, witness: Witness) -> None:
        # Results are shown again many times a second during a run: draw only what changed.
        shown = self._shown
        if shown is not None and shown[0] is witness and shown[1] == self._rendering.generation:
            return
        self._shown = (witness, self._rendering.generation)
        clear_layout(self._layout)
        for name, variable in witness.items():
            self._layout.addWidget(self._box(name, variable))

    def _box(self, name: str, variable: QuantifiedVariableAssignment) -> QWidget:
        value = variable.value
        if isinstance(value, dict):
            # A record: its fields as text, until renderers can draw records.
            return _VariableBox(DeclarationHeading(name, variable.type_name), None, _text(value_text(value)))
        data = to_array(value)
        look = self._rendering.look(variable.type_name)
        renderer = self._rendering.create_renderer(look)
        renderer.render(data)
        chooser = RendererField(self._rendering.registry, look.type_name, look.type_text, data)
        chooser.set_current(look.renderer)
        chooser.setMinimumWidth(RENDERER_FIELD_MIN_WIDTH)
        chooser.setToolTip(f"Drawn with the {look.renderer} renderer chosen for {look.type_name}")
        chooser.renderer_chosen.connect(lambda chosen: self._rendering.choose_renderer(look, chosen))
        return _VariableBox(DeclarationHeading(name, look.type_name), chooser, renderer.widget)


class _VariableBox(QFrame):
    def __init__(self, heading: QWidget, chooser: QWidget | None, content: QWidget):
        super().__init__()
        self.setObjectName("VariableBox")
        # As tall as its contents, not stretched to fill the card.
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        header = QFrame()
        header.setObjectName("VariableBoxHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 8, 8)
        header_layout.addWidget(heading, 1)
        if chooser is not None:
            label = QLabel("Renderer:", header)
            label.setObjectName("RendererLabel")
            header_layout.addWidget(label)
            header_layout.addWidget(chooser)

        body = QVBoxLayout()
        body.setContentsMargins(12, 14, 12, 14)
        body.addWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(header)
        layout.addLayout(body)


def _text(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("VariableValues")
    label.setFont(mono_font(14))
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label
