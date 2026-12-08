import os
import signal
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer

from vehicle_gui.error_handling import SafeApplication, install_exception_hooks, report_exception
from vehicle_gui.shell.MainWindow import MainWindow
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

        # Prefer a network input named like the model file stem, else use first network input.
        network_boxes = [box for box in window.spec_view.resources_panel.input_boxes if box.type == "Network"]
        if not network_boxes:
            return

        target_box = next((box for box in network_boxes if box.name == AUTOLOAD_NETWORK_PATH.stem), network_boxes[0])
        target_box.path = AUTOLOAD_NETWORK_PATH
        target_box.input_box.setText(AUTOLOAD_NETWORK_PATH.name)
        target_box.input_box.setToolTip(str(AUTOLOAD_NETWORK_PATH))
        target_box.is_loaded = True
        target_box.load_status_changed.emit(True)

    except Exception:
        report_exception(*sys.exc_info(), title="Autoload Error", parent=window)


def main():
    app = SafeApplication(sys.argv)
    apply_theme(app)
    install_exception_hooks()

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
