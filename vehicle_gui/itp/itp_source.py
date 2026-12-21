import tempfile
from pathlib import Path

from vehicle_lang.common.compiler.compile import compile
from vehicle_lang.common.compiler.typing import ITP


def itp_source(path: Path, itp: ITP) -> str:
    """
    The code Vehicle exports the saved specification to for the theorem
    prover, as a module named by `module_name`. Raises VehicleError if
    Vehicle can't compile it, e.g. as the prover doesn't support something
    the specification uses.
    """
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "export"
        compile(path, target=itp, output_file=output, module_name=module_name(path))
        return output.read_text(encoding="utf-8")


def module_name(path: Path) -> str:
    """The module the specification is exported as, and so the name the exported file is expected to have."""
    return path.stem
