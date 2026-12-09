from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMenu, QSizePolicy, QToolButton, QVBoxLayout, QWidget
from vehicle_lang.verify import Witness, WitnessValue

from vehicle_gui.components.DeclarationHeading import DeclarationHeading
from vehicle_gui.renderers.values import to_array, value_text
from vehicle_gui.theme.stylesheet import clear_layout, mono_font
from vehicle_gui.verification.WitnessRendering import VariableLook, WitnessRendering


class WitnessView(QWidget):
    """The values of a property's quantified variables, one box per variable, each drawn by its renderer."""

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._rendering = rendering
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(10)
        self._shown: Optional[tuple[str, Witness, int]] = None

    def show_witness(self, property_name: str, witness: Witness) -> None:
        # Results are shown again many times a second during a run: draw only what changed.
        shown = self._shown
        if shown is not None and shown[0] == property_name and shown[1] is witness and shown[2] == self._rendering.generation:
            return
        self._shown = (property_name, witness, self._rendering.generation)
        clear_layout(self._layout)
        for name, value in witness.items():
            self._layout.addWidget(self._box(property_name, name, value))

    def _box(self, property_name: str, name: str, value: WitnessValue) -> QWidget:
        if isinstance(value, dict):
            # A record: its fields as text, until renderers can draw records.
            return _VariableBox(DeclarationHeading(name, "record"), None, _text(value_text(value)))
        data = to_array(value)
        look = self._rendering.look(property_name, name, data.shape)
        renderer = self._rendering.create_renderer(look)
        renderer.render(data)
        chooser = _RendererButton(look, lambda chosen: self._rendering.choose_renderer(look, chosen))
        return _VariableBox(DeclarationHeading(name, look.type_name or look.type_text), chooser, renderer.widget)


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
            header_layout.addWidget(chooser)

        body = QVBoxLayout()
        body.setContentsMargins(12, 14, 12, 14)
        body.addWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(header)
        layout.addLayout(body)


class _RendererButton(QToolButton):
    """The renderer drawing a variable; a menu of the others if there are any."""

    def __init__(self, look: VariableLook, choose):
        super().__init__()
        self.setObjectName("RendererButton")
        self.setText(look.renderer)
        self.setToolTip(
            f"Drawn with the {look.renderer} renderer chosen for {look.type_name} on the Spec page"
            if look.type_name
            else "Its type couldn't be told, so it is shown as text"
        )
        others = [name for name in look.renderers if name != look.renderer]
        if others:
            menu = QMenu(self)
            for name in look.renderers:
                action = menu.addAction(name)
                action.setCheckable(True)
                action.setChecked(name == look.renderer)
                action.triggered.connect(lambda _checked, name=name: choose(name))
            self.setMenu(menu)
            self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        else:
            self.setEnabled(False)


def _text(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("VariableValues")
    label.setFont(mono_font(14))
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label
