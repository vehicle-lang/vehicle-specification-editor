import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class SourceKey:
    """
    What a piece of generated source is generated from: a saved
    specification, as its text is, the script that generates it (see
    `run_generator`), and the options that script is given, e.g. a logic.
    """

    script: str  # The module run with `python -m`.
    path: Path
    digest: str  # Of the saved text, so saving the same text again finds the same source.
    options: tuple[str, ...] = ()

    @classmethod
    def of(cls, script: str, path: Path, options: Iterable[str] = ()) -> "SourceKey":
        """The key for the specification as it is saved now. Raises OSError if it can't be read."""
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return cls(script, path.resolve(), digest, tuple(options))

    def arguments(self) -> list[str]:
        """The arguments for `python` that run the script."""
        return ["-m", self.script, str(self.path), *self.options]
