import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QPushButton,
    QWidget,
)


class VerifierSelectionWidget(QWidget):
    """Chooses a solver: one found on the PATH, or one the user browses to."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)

        self._dropdown = QComboBox(self)
        for name, paths in KNOWN_VERIFIERS:
            for path in paths:
                self._add_entry(f"{name}: {path}", path)

        browse_button = QPushButton("Choose…", self)
        browse_button.clicked.connect(self._on_browse_clicked)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._dropdown, 1)
        layout.addWidget(browse_button)

    def selected_verifier(self) -> Optional[Path]:
        return self._dropdown.currentData()

    def set_selected_verifier(self, path: Optional[Path]) -> None:
        """Selects the given solver, adding it to the list if it isn't there."""
        if path is None:
            return
        index = self._dropdown.findData(path)
        if index < 0:
            self._add_entry(str(path), path)
            index = self._dropdown.count() - 1
        self._dropdown.setCurrentIndex(index)

    def _add_entry(self, label: str, path: Path) -> None:
        self._dropdown.addItem(label, userData=path)

    def _on_browse_clicked(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Choose a solver", "", "All Files (*)")
        if file_path:
            self.set_selected_verifier(Path(file_path))


def which_all(cmd, mode=os.F_OK | os.X_OK, path=None) -> List[Path]:
    """Return a list of full paths to all executables named `cmd` on PATH."""
    if path is None:
        path = os.environ.get("PATH", os.defpath)
    paths = path.split(os.pathsep)

    # If cmd has a path separator, check it directly.
    if os.path.dirname(cmd):
        p = cmd
        return [Path(p)] if os.path.isfile(p) and os.access(p, mode) else []

    # Windows: respect PATHEXT; POSIX: just the name.
    exts = []
    if sys.platform == "win32":
        pathext = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD")
        exts = [e.lower() for e in pathext.split(os.pathsep)]
        if any(cmd.lower().endswith(e) for e in exts):
            exts = [""]

    candidates = [cmd + ext for ext in (exts or [""])]

    found: List[Path] = []
    seen = set()
    for d in paths:
        d = d.strip('"')
        if not d:
            continue
        for name in candidates:
            full = os.path.join(d, name)
            if os.path.isfile(full) and os.access(full, mode):
                # Deduplicate by real path to avoid repeats via symlinks.
                rp = os.path.realpath(full)
                if rp not in seen:
                    seen.add(rp)
                    found.append(Path(full))
    return found

KNOWN_VERIFIERS: List[Tuple[str,List[Path]]] = [
    ("Marabou", which_all("Marabou"))
]
