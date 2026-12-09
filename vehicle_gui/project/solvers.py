"""Finding the solvers Vehicle can verify with on the user's PATH."""

import os
import shutil
from pathlib import Path

# The solvers Vehicle supports, by executable name.
KNOWN_SOLVERS = ("Marabou",)


def found_solvers() -> list[Path]:
    """The known solvers found on the PATH, each once, in the PATH's order."""
    found: list[Path] = []
    seen: set[str] = set()
    for name in KNOWN_SOLVERS:
        for folder in os.environ.get("PATH", os.defpath).split(os.pathsep):
            if not folder.strip('"'):
                continue
            path = shutil.which(name, path=folder.strip('"'))
            if path is not None and os.path.realpath(path) not in seen:
                seen.add(os.path.realpath(path))
                found.append(Path(path))
    return found
