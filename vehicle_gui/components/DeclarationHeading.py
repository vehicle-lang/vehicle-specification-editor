from typing import Optional

from PyQt6.QtWidgets import QGridLayout, QLabel, QWidget

from vehicle_gui.theme.stylesheet import mono_font


class DeclarationHeading(QWidget):
    """
    A declaration's name and type, written as in the specification:
    `name : type`. If the type doesn't fit beside the name, it goes on the
    line below, broken before its arrows if it is still too long.
    """

    SPACING = 6
    INDENT = 16

    def __init__(self, name: str, type_text: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._parts = [part.strip() for part in type_text.split("->")]

        self._name = QLabel(name)
        self._name.setObjectName("DeclarationName")
        self._name.setFont(mono_font(12))
        self._colon = QLabel(":")
        self._colon.setObjectName("DeclarationColon")
        self._colon.setFont(mono_font(12))
        self._type = QLabel()
        self._type.setObjectName("DeclarationType")
        self._type.setFont(mono_font(12))
        self._type.setToolTip(type_text)
        # Lets the heading be narrower than the type on one line, so that it can be resized and rearranged.
        self._type.setMinimumWidth(1)

        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setHorizontalSpacing(self.SPACING)
        self._layout.setVerticalSpacing(2)
        self._layout.addWidget(self._name, 0, 0)
        self._layout.addWidget(self._colon, 0, 1)
        self._layout.setColumnStretch(3, 1)
        self._beside: Optional[bool] = None
        self._arrange()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrange()

    def _arrange(self) -> None:
        one_line = " → ".join(self._parts)
        metrics = self._type.fontMetrics()
        beside_width = (
            self._name.sizeHint().width() + self._colon.sizeHint().width() + 2 * self.SPACING
            + metrics.horizontalAdvance(one_line)
        )
        beside = self.width() == 0 or beside_width <= self.width()
        fits_below = metrics.horizontalAdvance(one_line) <= self.width() - self.INDENT
        self._type.setText(one_line if beside or fits_below else "\n→ ".join(self._parts))

        if beside != self._beside:
            self._beside = beside
            self._layout.removeWidget(self._type)
            if beside:
                self._type.setContentsMargins(0, 0, 0, 0)
                self._layout.addWidget(self._type, 0, 2)
            else:
                self._type.setContentsMargins(self.INDENT, 0, 0, 0)
                self._layout.addWidget(self._type, 1, 0, 1, 4)
