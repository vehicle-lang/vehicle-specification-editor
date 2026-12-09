from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QWidget

from vehicle_gui.theme.stylesheet import mono_font


class DeclarationHeading(QWidget):
    """
    A declaration's name and type. Written as in the specification,
    `name : type`; or, spread, the name at the left and the type at the
    right, without the colon. If the type doesn't fit beside the name, it
    goes on the line below, broken before its arrows if it is still too long.
    """

    SPACING = 6
    INDENT = 16  # Of the type on the line below, when not spread.

    def __init__(
        self,
        name: str,
        type_text: str,
        spread: bool = False,
        font_size: int = 12,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._parts = [part.strip() for part in type_text.split("->")]
        self._spread = spread

        # Each label is the heading's from the start: one shown without a
        # parent would be a window of its own, which on Wayland makes GNOME
        # show a busy cursor while it waits for the window to be activated.
        self._name = self._label(name, "DeclarationName", font_size)
        self._colon = None if spread else self._label(":", "DeclarationColon", font_size)
        self._type = self._label("", "DeclarationType", font_size)
        self._type.setToolTip(type_text)
        # Lets the heading be narrower than the type on one line, so that it can be resized and rearranged.
        self._type.setMinimumWidth(1)

        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setHorizontalSpacing(self.SPACING)
        self._layout.setVerticalSpacing(2)
        self._layout.addWidget(self._name, 0, 0)
        if self._colon is not None:
            self._layout.addWidget(self._colon, 0, 1)
        self._layout.setColumnStretch(3, 1)
        self._beside: Optional[bool] = None
        self._arrange()

    def _label(self, text: str, name: str, font_size: int) -> QLabel:
        label = QLabel(text, self)
        label.setObjectName(name)
        label.setFont(mono_font(font_size))
        return label

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrange()

    def _arrange(self) -> None:
        one_line = " → ".join(self._parts)
        metrics = self._type.fontMetrics()
        colon = 0 if self._colon is None else self._colon.sizeHint().width() + self.SPACING
        beside_width = self._name.sizeHint().width() + colon + self.SPACING + metrics.horizontalAdvance(one_line)
        beside = self.width() == 0 or beside_width <= self.width()
        indent = 0 if self._spread else self.INDENT
        fits_below = metrics.horizontalAdvance(one_line) <= self.width() - indent
        self._type.setText(one_line if beside or fits_below else "\n→ ".join(self._parts))

        if beside != self._beside:
            self._beside = beside
            self._layout.removeWidget(self._type)
            if beside:
                self._type.setContentsMargins(0, 0, 0, 0)
                if self._spread:
                    self._layout.addWidget(self._type, 0, 3, Qt.AlignmentFlag.AlignRight)
                else:
                    self._layout.addWidget(self._type, 0, 2)
            else:
                self._type.setContentsMargins(indent, 0, 0, 0)
                self._layout.addWidget(self._type, 1, 0, 1, 4, Qt.AlignmentFlag.AlignLeft)
