from pathlib import Path
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFileDialog, QMessageBox, QPushButton, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.error_handling import show_user_error
from vehicle_gui.generated.CodeView import CodeView
from vehicle_gui.generated.GeneratedSourcePage import GeneratedSourcePage, SourceWording
from vehicle_gui.generated.SourceKey import SourceKey
from vehicle_gui.itp.ItpTarget import ITP_TARGETS, ItpTarget, itp_target
from vehicle_gui.itp.itp_source import module_name

GENERATE_ITP = "vehicle_gui.itp.generate_itp"

_WORDING = SourceWording(
    nothing="No code to export",
    nothing_text="The exported code appears here once the specification is saved and type-checks.",
    loading="Exporting the specification",
    loading_text="Vehicle is compiling the specification for the theorem prover.",
    failure="Vehicle couldn't export the specification",
    card_title="Exported code",
)


class ItpPage(GeneratedSourcePage):
    """
    The ITP page: the code Vehicle exports the saved specification to for an
    interactive theorem prover, chosen beside it, to read and to save.
    """

    target_changed = pyqtSignal(str)  # The chosen target's name.

    def __init__(self, parent: QWidget | None = None):
        self._target: ItpTarget = ITP_TARGETS[0]
        self._picker = QComboBox()
        self._picker.setObjectName("LogicPicker")  # The Training page's look.
        for target in ITP_TARGETS:
            self._picker.addItem(target.name, target.name)
        self._export = QPushButton("Export…")
        self._export.setProperty("variant", "primary")
        self._export.setToolTip("Save the code to a file")
        self._export.setEnabled(False)
        side = Card("Theorem prover", help_text=_TARGET_HELP)
        side.body.addWidget(self._picker)
        side.body.addSpacing(4)
        side.body.addWidget(self._export)
        super().__init__(_WORDING, CodeView(), side, parent=parent)
        self.setObjectName("ItpPage")

        self._picker.activated.connect(self._on_target_picked)
        self._export.clicked.connect(self._save)
        self.source_changed.connect(lambda source: self._export.setEnabled(source is not None))
        self._show_target()

    def show_target(self, name: Optional[str]) -> None:
        """The theorem prover chosen for the specification before, if any, e.g. as saved with it."""
        self._target = itp_target(name) or ITP_TARGETS[0]
        self._show_target()
        self._refresh()

    def _key(self, path: Path, summary: SpecificationSummary) -> Optional[SourceKey]:
        return SourceKey.of(GENERATE_ITP, path, [self._target.name])

    def _show_target(self) -> None:
        self._picker.setCurrentIndex(self._picker.findData(self._target.name))
        self._set_details(f"for {self._target.name}, from the saved specification")
        self._view.set_language(self._target.language)

    def _on_target_picked(self, index: int) -> None:
        target = itp_target(self._picker.itemData(index))
        if target is not None and target != self._target:
            self._target = target
            self._show_target()
            self.target_changed.emit(target.name)
            self._refresh()

    def _save(self) -> None:
        source, path, target = self.source, self._path, self._target
        if source is None or path is None:
            return
        module = module_name(path)
        chosen, _ = QFileDialog.getSaveFileName(
            self, f"Export to {target.name}", str(path.with_name(module + target.extension)),
            f"{target.name} (*{target.extension})",
        )
        if not chosen or not self._confirm_name(Path(chosen), module):
            return
        try:
            Path(chosen).write_text(source, encoding="utf-8")
        except OSError as error:
            show_user_error(f"Couldn't save the code: {error.strerror}", title="Not exported", parent=self)

    def _confirm_name(self, chosen: Path, module: str) -> bool:
        """Whether to save under that name, asked if the prover won't accept a file of that name."""
        if not self._target.file_named_after_module or chosen.stem == module:
            return True
        reply = QMessageBox.question(
            self, "Export under another name",
            f"The code defines the module {module}, and {self._target.name} only accepts it in a file "
            f"named {module}{self._target.extension}. Save it as {chosen.name} anyway?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return reply == QMessageBox.StandardButton.Save


_TARGET_HELP = (
    "The interactive theorem prover to export the specification to, so that its properties can be used "
    "in proofs there. The module is named after the specification's file.\n\n"
    "Not every prover supports everything Vehicle's language can say; if one doesn't, Vehicle says what "
    "it couldn't export."
)
