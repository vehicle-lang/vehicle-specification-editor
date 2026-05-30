import sys
import os
from PyQt6.QtCore import QTimer
from vehicle_gui.main_widget import VehicleGUI
from vehicle_gui import VEHICLE_DIR
from vehicle_gui.error_handling import SafeApplication, install_exception_hooks, report_exception
from vehicle_gui.vehicle.vcl_bindings import CACHE_DIR
from vehicle_gui.counter_example_view.counter_example_tab import RENDERERS_DIR
import signal

signal.signal(signal.SIGINT, signal.SIG_DFL)

os.makedirs(VEHICLE_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(RENDERERS_DIR, exist_ok=True)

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

        editor.status_bar.showMessage(f"Opened: {AUTOLOAD_SPEC_PATH}", 3000)
        editor.set_vcl_path(AUTOLOAD_SPEC_PATH)

        if not editor.is_valid_vcl():
            return

        editor.input_view.load_inputs(editor.vcl_bindings)
        properties = editor.vcl_bindings.properties()
        editor.verifier_options_dialog.set_properties(properties)

        # Prefer a network input named like the model file stem, else use first network input.
        model_stem = os.path.splitext(os.path.basename(AUTOLOAD_NETWORK_PATH))[0]
        network_boxes = [box for box in editor.input_view.input_boxes if box.type == "Network"]
        if not network_boxes:
            editor._update_verify_button_state()
            return

        target_box = next((box for box in network_boxes if box.name == model_stem), network_boxes[0])
        target_box.path = AUTOLOAD_NETWORK_PATH
        target_box.input_box.setText(os.path.basename(AUTOLOAD_NETWORK_PATH))
        target_box.input_box.setToolTip(AUTOLOAD_NETWORK_PATH)
        target_box.is_loaded = True
        target_box.load_status_changed.emit(True)

        editor._update_verify_button_state()
    except Exception as e:
        del e
        report_exception(*sys.exc_info(), title="Autoload Error", parent=editor)

def main():
    app = SafeApplication(sys.argv)
    install_exception_hooks()
    # Set application style
    app.setStyle("Fusion")
    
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