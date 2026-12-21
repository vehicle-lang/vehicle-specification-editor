"""
Prints the Python loss function for a saved specification, for `TrainingPage`.

Usage: python -m vehicle_gui.training.generate_loss SPECIFICATION LOGIC [NAME=VALUE ...]
where LOGIC is a differentiable logic's name, e.g. DL2Loss, and each NAME=VALUE
gives a parameter a value. See `run_generator` for what it does on failure.
"""

import sys
from pathlib import Path

from vehicle_gui.generated.run_generator import run_generator
from vehicle_gui.training.loss_source import loss_source


def _generate(path: Path, options: list[str]) -> str:
    logic, *assignments = options
    values = dict(assignment.split("=", 1) for assignment in assignments)
    return loss_source(path, logic, values)


if __name__ == "__main__":
    sys.exit(run_generator(_generate, sys.argv[1:]))
