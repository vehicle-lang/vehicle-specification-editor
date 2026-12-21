"""
The body of a script that `SourceGenerator` runs to generate source.

Generating is done in a process of its own because Vehicle holds Python's
global lock while it compiles, which would freeze the window if it were done
in a thread.
"""

import sys
from pathlib import Path
from typing import Callable

from vehicle_lang import VehicleError


def run_generator(generate: Callable[[Path, list[str]], str], arguments: list[str]) -> int:
    """
    Prints the source `generate` makes from the specification and options
    in `arguments`, as `SourceKey.arguments` passes them, and returns 0. If
    Vehicle can't compile the specification or an option isn't one it can
    take, writes why on standard error instead and returns 1.
    """
    path, *options = arguments
    try:
        source = generate(Path(path), options)
    except (VehicleError, ValueError) as error:
        sys.stderr.write(str(error))
        return 1
    sys.stdout.write(source)
    return 0
