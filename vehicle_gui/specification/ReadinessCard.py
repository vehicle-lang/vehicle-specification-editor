from dataclasses import dataclass

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QWidget

from vehicle_gui.components.Card import Card
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap
from vehicle_gui.theme.stylesheet import set_style_property


@dataclass(frozen=True)
class Check:
    """One thing that must be true before verifying, e.g. "Networks: 1 of 1 loaded"."""

    label: str
    value: str
    ok: bool


def readiness_checks(resources: SpecResources, resolved: ResolvedSummary, saved: bool) -> list[Check]:
    """What stands between the specification and verifying it."""
    summary = resources.summary
    checks = [Check("Saved", "Yes" if saved else "Not yet", saved)]
    if summary is None:
        return checks + [Check("Type-checks", "Checked when saved", False)]
    checks.append(Check("Type-checks", "No errors", True))
    not_done = set(resources.missing()) | set(resolved.invalid())
    for label, declarations, verb in (
        ("Networks", summary.networks, "loaded"),
        ("Datasets", summary.datasets, "loaded"),
        ("Parameters", summary.parameters, "set"),
    ):
        if declarations:
            done = sum(1 for d in declarations if d.name not in not_done)
            checks.append(Check(label, f"{done} of {len(declarations)} {verb}", done == len(declarations)))
    count = len(summary.properties)
    checks.append(Check("Properties", f"{count} to verify" if count else "None declared", count > 0))
    return checks


class ReadinessCard(Card):
    """
    A checklist saying whether the specification is ready to verify. When it
    isn't, the badge turns red and the checks still to do are marked in red.
    """

    BADGE_SIZE = 24

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Ready to verify", parent=parent)
        self.title.setObjectName("ReadinessTitle")
        self._badge = QLabel()
        self._badge.setObjectName("ReadinessBadge")
        self._badge.setFixedSize(self.BADGE_SIZE, self.BADGE_SIZE)
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heading.insertWidget(0, self._badge)
        self.heading.setSpacing(10)

        divider = QFrame()
        divider.setObjectName("CardDivider")
        divider.setFixedHeight(1)
        self.body.addWidget(divider)
        self.body.addSpacing(2)

        self._grid = QGridLayout()
        self._grid.setHorizontalSpacing(10)
        self._grid.setVerticalSpacing(10)
        self._grid.setColumnStretch(1, 1)
        self.body.addLayout(self._grid)
        self._rows: list[_CheckRow] = []

    def show_checks(self, checks: list[Check]) -> None:
        # Rows are reused, rather than rebuilt, as this is called on every change.
        while len(self._rows) < len(checks):
            self._rows.append(_CheckRow(self._grid, len(self._rows), self))
        for row, check in zip(self._rows, checks):
            row.show_check(check)
        for row in self._rows[len(checks):]:
            row.set_visible(False)

        to_do = sum(1 for check in checks if not check.ok)
        ready = to_do == 0
        self.title.setText("Ready to verify" if ready else "Not ready to verify")
        self.set_subtitle("" if ready else f"{to_do} thing{'s' if to_do > 1 else ''} to do first, marked below.")
        colour = Colors.HOLDS if ready else Colors.ERROR_TEXT
        self._badge.setPixmap(pixmap("check" if ready else "alert", 16, colour, stroke_width=2.6))
        set_style_property(self._badge, "ready", ready)


class _CheckRow:
    """The widgets for one check, in a row of the checklist's grid."""

    MARK_SIZE = 12

    def __init__(self, grid: QGridLayout, row: int, parent: QWidget):
        self._mark = QLabel(parent)
        self._mark.setFixedSize(self.MARK_SIZE, self.MARK_SIZE)
        self._label = QLabel(parent)
        self._label.setObjectName("CheckLabel")
        self._value = QLabel(parent)
        self._value.setObjectName("CheckValue")
        self._value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self._mark, row, 0, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self._label, row, 1)
        grid.addWidget(self._value, row, 2)

    def show_check(self, check: Check) -> None:
        self._label.setText(check.label)
        self._value.setText(check.value)
        mark, colour = ("check", Colors.HOLDS) if check.ok else ("cross", Colors.ERROR_MARKER)
        self._mark.setPixmap(pixmap(mark, self.MARK_SIZE, colour, stroke_width=3))
        set_style_property(self._value, "ok", check.ok)
        self.set_visible(True)

    def set_visible(self, visible: bool) -> None:
        for widget in (self._mark, self._label, self._value):
            widget.setVisible(visible)
