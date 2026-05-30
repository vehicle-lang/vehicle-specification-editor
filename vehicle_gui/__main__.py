import sys
import os
from PyQt6.QtCore import QTimer
from vehicle_gui.VehicleGUI import VehicleGUI
from vehicle_gui.settings import VEHICLE_DIR
from vehicle_gui.error_handling import SafeApplication, install_exception_hooks, report_exception
from vehicle_gui.settings import CACHE_DIR
from vehicle_gui.settings import RENDERERS_DIR
import signal

signal.signal(signal.SIGINT, signal.SIG_DFL)

AUTOLOAD_SPEC_PATH = "/home/matthew/Code/vehicle/examples/windController/windController.vcl"
AUTOLOAD_NETWORK_PATH = "/home/matthew/Code/vehicle/examples/windController/controller.onnx"


def _autoload_wind_controller(editor: VehicleGUI) -> None:
    """Load the windController spec and pre-fill the network input path."""
    if not os.path.isfile(AUTOLOAD_SPEC_PATH):
        print(f"Autoload skipped: specification not found: {AUTOLOAD_SPEC_PATH}")
        return
    if not os.path.isfile(AUTOLOAD_NETWORK_PATH):
        print(f"Autoload skipped: network not found: {AUTOLOAD_NETWORK_PATH}")
        return

    try:
        with open(AUTOLOAD_SPEC_PATH, "r", encoding="utf-8") as file:
            editor.editor.setPlainText(file.read())

        editor.input_model.set_specification_path(AUTOLOAD_SPEC_PATH)
        editor.input_model.type_check()

        # Prefer a network input named like the model file stem, else use first network input.
        model_stem = os.path.splitext(os.path.basename(AUTOLOAD_NETWORK_PATH))[0]
        network_boxes = [box for box in editor.resources_panel.input_boxes if box.type == "Network"]
        if not network_boxes:
            return

        target_box = next((box for box in network_boxes if box.name == model_stem), network_boxes[0])
        target_box.path = AUTOLOAD_NETWORK_PATH
        target_box.input_box.setText(os.path.basename(AUTOLOAD_NETWORK_PATH))
        target_box.input_box.setToolTip(AUTOLOAD_NETWORK_PATH)
        target_box.is_loaded = True
        target_box.load_status_changed.emit(True)

    except Exception as e:
        del e
        report_exception(*sys.exc_info(), title="Autoload Error", parent=editor)

def main():
    app = SafeApplication(sys.argv)
    # Set application style
    app.setStyle("Fusion")

    install_exception_hooks()
    
    try:
        editor = VehicleGUI()
        editor.show()
        QTimer.singleShot(0, lambda: _autoload_wind_controller(editor))
        exit_code = app.exec()
        
        # Use os._exit to avoid Python cleanup that causes segfaults
        os._exit(exit_code)
        
    except Exception as e:
        del e
        report_exception(*sys.exc_info(), title="Startup Error")
        os._exit(1)

if __name__ == "__main__":
    main()