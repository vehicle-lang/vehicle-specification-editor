import os
from pathlib import Path

VEHICLE_DIR = Path.home() / ".vehicle" / "GUI"
SPECS_DIR = VEHICLE_DIR / "specs"
RENDERERS_DIR = VEHICLE_DIR / "renderers"
VEHICLE_PATH = VEHICLE_DIR / "vehicle"

SPECS_DIR.mkdir(parents=True, exist_ok=True)
RENDERERS_DIR.mkdir(parents=True, exist_ok=True)


def use_own_vehicle_path() -> None:
    """
    Points Vehicle at a folder of the GUI's own for its standard library and
    the compiled copy it caches (`VEHICLE_PATH`, otherwise `~/.vehicle`), unless
    VEHICLE_PATH is already set. Each Vehicle build writes its own standard
    library there, so a different build sharing `~/.vehicle`, such as a
    development copy, leaves one the GUI's build can't read. Child processes,
    e.g. the language server and the loss generator, inherit it.

    TODO: Undo this if and when the GUI is merged into the main Vehicle
    repository, as the GUI and Vehicle will then always be the same build.
    """
    os.environ.setdefault("VEHICLE_PATH", str(VEHICLE_PATH))
