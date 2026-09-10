import os
from pathlib import Path
import sys
from typing import List, Tuple
import os
from pathlib import Path
from typing import List

from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)


class VerifierSelectionWidget(QWidget):
    def __init__(self, parent):
        super().__init__(parent)

        self.verifier_dropdown = QComboBox(self)
        for (name, paths) in KNOWN_VERIFIERS:
            for path in paths:
                self._add_verifier_entry(name, path)

        find_verifier_button = QPushButton("Find Verifier", self)
        find_verifier_button.clicked.connect(self._on_load_verifier_clicked)

        layout = QHBoxLayout()
        layout.addWidget(QLabel("Verifier:"))
        layout.addWidget(self.verifier_dropdown, 1)
        layout.addWidget(find_verifier_button)
        self.setLayout(layout)

    def _on_load_verifier_clicked(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Marabou Verifier",
            "",
            "Marabou Verifier (Marabou*);;All Files (*)",
        )
        if not file_path:
            return

        if file_path not in self.verifier_paths:
            insert_index = max(self.verifier_dropdown.count() - 1, 0)
            self.verifier_dropdown.insertItem(insert_index, file_path, user_data=file_path)

        self.verifier_dropdown.setCurrentText(file_path)

    def _add_verifier_entry(self, verifier_name: str, verifier_path:Path) -> None:
        self.verifier_dropdown.addItem(f"{verifier_name}: {verifier_path}", userData=verifier_path)

    def selected_verifier(self) -> Path:
        selected_path = self.verifier_dropdown.currentData()
        if isinstance(selected_path, str):
            return selected_path
        return self.verifier_dropdown.currentText()
    

def which_all(cmd, mode=os.F_OK | os.X_OK, path=None) -> List[Path]:
    """Return a list of full paths to all executables named `cmd` on PATH."""
    if path is None:
        path = os.environ.get("PATH", os.defpath)
    paths = path.split(os.pathsep)

    # If cmd has a path separator, check it directly.
    if os.path.dirname(cmd):
        p = cmd
        return [p] if os.path.isfile(p) and os.access(p, mode) else []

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
                    found.append(full)
    return found

KNOWN_VERIFIERS: List[Tuple[str,List[Path]]] = [
    ("Marabou", which_all("Marabou"))
]