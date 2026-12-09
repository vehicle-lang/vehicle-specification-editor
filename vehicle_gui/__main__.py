import os
import signal
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer

from vehicle_gui.desktop_entry import register_at_startup
from vehicle_gui.diagnostics import StallWatchdog
from vehicle_gui.error_handling import SafeApplication, install_exception_hooks, report_exception
from vehicle_gui.shell.MainWindow import MainWindow
from vehicle_gui.theme.app_icon import app_icon
from vehicle_gui.theme.stylesheet import apply_theme

signal.signal(signal.SIGINT, signal.SIG_DFL)

# For development: set VEHICLE_GUI_AUTOLOAD=1 to open this specification, with
# its network loaded, instead of the start screen.
AUTOLOAD_SPEC_PATH = Path("/home/matthew/Code/vehicle/examples/acasXu/acasXu.vcl")
AUTOLOAD_NETWORK_PATH = Path("/home/matthew/Code/vehicle/examples/acasXu/acasXu_1_7.onnx")


def _autoload(window: MainWindow) -> None:
    """Open the autoload specification and pre-fill its network."""
    for path in (AUTOLOAD_SPEC_PATH, AUTOLOAD_NETWORK_PATH):
        if not path.is_file():
            print(f"Autoload skipped: not found: {path}")
            return

    try:
        if not window.files.open(AUTOLOAD_SPEC_PATH):
            return

        summary = window.resources.summary
        if summary is not None:
            for network in summary.networks:
                window.resources.set_network(network.name, AUTOLOAD_NETWORK_PATH)

    except Exception:
        report_exception(*sys.exc_info(), title="Autoload Error", parent=window)


def main():
    app = SafeApplication(sys.argv)
    apply_theme(app)
    app.setApplicationName("Vehicle")
    app.setDesktopFileName("vehicle-gui")  # On Wayland, the icon comes from a desktop file of this name.
    app.setWindowIcon(app_icon())
    register_at_startup()
    install_exception_hooks()
    if os.environ.get("VEHICLE_GUI_WATCHDOG"):
        app.watchdog = StallWatchdog()

    try:
        window = MainWindow()
        window.show()
        if os.environ.get("VEHICLE_GUI_AUTOLOAD"):
            QTimer.singleShot(0, lambda: _autoload(window))
        exit_code = app.exec()

        # Use os._exit to avoid Python cleanup that causes segfaults
        os._exit(exit_code)

    except Exception:
        report_exception(*sys.exc_info(), title="Startup Error")
        os._exit(1)


if __name__ == "__main__":
    main()
