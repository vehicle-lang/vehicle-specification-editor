import os

from vehicle_gui.counter_example_view.variable_renderer import Path
from pathlib import Path

VEHICLE_DIR = os.path.join(os.path.expanduser("~"), ".vehicle", "GUI")
CACHE_DIR = Path(VEHICLE_DIR) / "cache"
RENDERERS_DIR = Path(VEHICLE_DIR) / "renderers"

os.makedirs(VEHICLE_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(RENDERERS_DIR, exist_ok=True)
