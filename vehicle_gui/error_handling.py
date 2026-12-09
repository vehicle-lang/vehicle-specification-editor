import sys
import threading
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget
from vehicle_lang.error import VehicleError, VehicleInternalError


ISSUES_URL = "https://github.com/vehicle-lang/vehicle-specification-editor/issues"
VEHICLE_ISSUES_URL = "https://github.com/vehicle-lang/vehicle/issues"
_error_dialog_open = False


def show_user_error(
    message: str,
    *,
    title: str,
    details: str | None = None,
    parent: QWidget | None = None,
    icon: QMessageBox.Icon = QMessageBox.Icon.Warning,
) -> None:
    """Show a standard dialog for user-facing validation or usage errors."""
    global _error_dialog_open

    app = QApplication.instance()
    if app is None:
        print(f"{title}: {message}", file=sys.stderr)
        if details:
            print(details, file=sys.stderr)
        return

    if _error_dialog_open:
        return

    _error_dialog_open = True
    try:
        dialog_parent = parent if parent is not None else app.activeWindow()
        dialog = QMessageBox(dialog_parent)
        dialog.setIcon(icon)
        dialog.setWindowTitle(title)
        dialog.setText(message)
        if details:
            dialog.setDetailedText(details)
        dialog.exec()
    finally:
        _error_dialog_open = False


def show_unexpected_error(
    message: str,
    *,
    title: str = "Unexpected Error",
    details: str | None = None,
    parent: QWidget | None = None,
    report_to: str = ISSUES_URL,
) -> None:
    """Show a standard unexpected-error dialog, saying where to report it: here, unless it is Vehicle's bug."""
    global _error_dialog_open

    app = QApplication.instance()
    if app is None:
        print(f"{title}: {message}", file=sys.stderr)
        if details:
            print(details, file=sys.stderr)
        print(f"Please report this error to: {report_to}", file=sys.stderr)
        return

    if _error_dialog_open:
        return

    _error_dialog_open = True
    try:
        dialog_parent = parent if parent is not None else app.activeWindow()
        dialog = QMessageBox(dialog_parent)
        dialog.setIcon(QMessageBox.Icon.Critical)
        dialog.setWindowTitle(title)
        dialog.setText(message)
        dialog.setInformativeText(
            "Please report this error to:\n"
            f"{report_to}"
        )
        if details:
            dialog.setDetailedText(details)
        dialog.exec()
    finally:
        _error_dialog_open = False


def show_failure(error: BaseException, *, title: str, parent: QWidget | None = None) -> None:
    """
    Shows why something Vehicle was doing failed: as the user's to fix if
    Vehicle says so, otherwise as a bug to report.
    """
    if isinstance(error, VehicleError) and not isinstance(error, VehicleInternalError):
        show_user_error(str(error), title=title, parent=parent)
    else:
        details = "".join(traceback.format_exception(error))
        report_to = VEHICLE_ISSUES_URL if isinstance(error, VehicleInternalError) else ISSUES_URL
        show_unexpected_error(f"{title}: {error}", title=title, details=details, parent=parent, report_to=report_to)


def report_exception(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback,
    *,
    title: str = "Unexpected Error",
    parent: QWidget | None = None,
) -> None:
    """Report an uncaught exception via stderr and a user-facing error dialog."""
    if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    details = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    message = f"{exc_type.__name__}: {exc_value}"
    print(details, file=sys.stderr)
    show_unexpected_error(message, title=title, details=details, parent=parent)


def install_exception_hooks() -> None:
    """Install process-wide exception hooks for uncaught Python errors."""

    def _sys_hook(exc_type, exc_value, exc_traceback):
        report_exception(exc_type, exc_value, exc_traceback)

    def _thread_hook(args):
        report_exception(
            args.exc_type,
            args.exc_value,
            args.exc_traceback,
            title="Background Error",
        )

    sys.excepthook = _sys_hook
    threading.excepthook = _thread_hook


class SafeApplication(QApplication):
    """QApplication that converts unexpected event-handler exceptions into dialogs."""

    def notify(self, receiver, event):
        try:
            return super().notify(receiver, event)
        except Exception:
            report_exception(*sys.exc_info())
            return False