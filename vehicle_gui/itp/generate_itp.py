"""
Prints the code a saved specification exports to for a theorem prover, for `ItpPage`.

Usage: python -m vehicle_gui.itp.generate_itp SPECIFICATION ITP
where ITP is the name of one of `vehicle_lang`'s ITPs, e.g. Agda. See
`run_generator` for what it does on failure.
"""

import sys
from pathlib import Path

from vehicle_lang.common.compiler.typing import ITP

from vehicle_gui.generated.run_generator import run_generator
from vehicle_gui.itp.itp_source import itp_source


def _generate(path: Path, options: list[str]) -> str:
    (name,) = options
    return itp_source(path, ITP[name])


if __name__ == "__main__":
    sys.exit(run_generator(_generate, sys.argv[1:]))
