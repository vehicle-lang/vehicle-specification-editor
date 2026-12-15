"""
Prints the Python loss function for a saved specification, for `LossGenerator`.

Run in a process of its own because Vehicle holds Python's global lock while
it compiles, which would freeze the window if it were done in a thread.

Usage: python -m vehicle_gui.training.generate_loss SPECIFICATION LOGIC [NAME=VALUE ...]
where LOGIC is a differentiable logic's name, e.g. DL2Loss, and each NAME=VALUE
gives a parameter a value. Exits with 1, and why on standard error, if Vehicle
can't compile the specification or a value isn't one Vehicle can take.
"""

import sys
from pathlib import Path

from vehicle_lang.error import VehicleError

from vehicle_gui.training.loss_source import loss_source


def main(arguments: list[str]) -> int:
    path, logic, *assignments = arguments
    values = dict(assignment.split("=", 1) for assignment in assignments)
    try:
        source = loss_source(Path(path), logic, values)
    except (VehicleError, ValueError) as error:
        sys.stderr.write(str(error))
        return 1
    sys.stdout.write(source)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
