from typing import Optional

from PyQt6.QtCore import QObject

from vehicle_gui.specification.LineMarker import LineMarker, MarkerShape
from vehicle_gui.specification.SpecificationView import SpecificationView
from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.InputChange import joined
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address
from vehicle_gui.verification.wording import group_subtitle, subtitle

# How each status is marked beside its property; those not here aren't marked.
_MARKS = {
    Status.HOLDS: (MarkerShape.CIRCLE, Colors.HOLDS, "holds"),
    Status.FAILS: (MarkerShape.SQUARE, Colors.FAILS, "fails"),
    Status.UNDECIDED: (MarkerShape.CIRCLE, Colors.UNDECIDED, "undecided"),
    Status.VERIFYING: (MarkerShape.RING, Colors.ACCENT, "verifying"),
}


class ResultMarkers(QObject):
    """
    Marks each property's last result beside its declaration in the editor's
    margin, faded if it may be out of date: if the text, or a resource the
    property depends on, has changed since.
    """

    def __init__(self, results: VerificationResults, view: SpecificationView, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._results = results
        self._view = view
        results.changed.connect(self._update)

    def _update(self) -> None:
        markers = []
        for summary in self._results.properties:
            address = scalar_address(summary.name)
            status = self._results.status(address)
            if status not in _MARKS:
                continue
            shape, colour, kind = _MARKS[status]
            if self._results.is_group(summary.name):
                found = group_subtitle(self._results.group_counts(summary.name), status)
            else:
                found = subtitle(self._results.result(address))
            changes = self._results.changes(summary.name)
            verb = "has" if len(changes) == 1 else "have"
            stale = f"\nIt may be out of date: {joined(changes)} {verb} changed since." if changes else ""
            markers.append(LineMarker(
                key=summary.name,
                line=summary.provenance.lineno,
                shape=shape,
                colour=colour,
                kind=kind,
                tooltip=f"{summary.name}: {status.label.lower()}. {found}.{stale}\nClick to see it on the Verify page.",
                stale=bool(changes),
            ))
        # The key to them follows the order of the statuses, not of the properties.
        kinds = [kind for _shape, _colour, kind in _MARKS.values()]
        self._view.show_markers(sorted(markers, key=lambda marker: kinds.index(marker.kind)))
