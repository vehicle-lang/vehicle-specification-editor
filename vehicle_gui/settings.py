from pathlib import Path

VEHICLE_DIR = Path.home() / ".vehicle" / "GUI"
SPECS_DIR = VEHICLE_DIR / "specs"
RENDERERS_DIR = VEHICLE_DIR / "renderers"

SPECS_DIR.mkdir(parents=True, exist_ok=True)
RENDERERS_DIR.mkdir(parents=True, exist_ok=True)
