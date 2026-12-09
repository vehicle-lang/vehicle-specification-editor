"""
The application's entry in the Linux desktop's application list, with its icon.

GNOME and KDE on Wayland take a window's icon from the desktop file named by
`QApplication.setDesktopFileName`, not from the window, so without one the dock
shows a generic icon. pip can't run code when it installs a package, so the
application adds its entry each time it starts (`register_at_startup`), writing
only what is missing or out of date. `vehicle-gui-desktop-entry --uninstall`
removes it, for after `pip uninstall`.
"""

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QGuiApplication

from vehicle_gui.theme.app_icon import ICON_SIZES, icon_pixmap

# Matches `setDesktopFileName` in `__main__.py`.
APP_ID = "vehicle-gui"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def launch_command() -> str:
    """The `vehicle-gui` script of the running Python's environment if it has one, else that Python running the package."""
    script = Path(sys.executable).parent / APP_ID
    command = [str(script)] if script.is_file() else [sys.executable, "-m", "vehicle_gui"]
    return " ".join(shlex.quote(part) for part in command)


def entry_text(command: str) -> str:
    return "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Name=Vehicle",
        "GenericName=Specification editor",
        "Comment=Write, verify and search neural network specifications",
        f"Exec={command}",
        f"Icon={APP_ID}",
        f"StartupWMClass={APP_ID}",
        "Terminal=false",
        "Categories=Development;Science;",
        "",
    ])


class DesktopEntry:
    """The desktop file and icons under one XDG data folder: what they should hold, and writing or removing them."""

    def __init__(self, data: Path, command: str):
        self._data = data
        self._command = command

    @property
    def desktop_file(self) -> Path:
        return self._data / "applications" / f"{APP_ID}.desktop"

    def icon_file(self, size: int) -> Path:
        return self._data / "icons" / "hicolor" / f"{size}x{size}" / "apps" / f"{APP_ID}.png"

    def paths(self) -> list[Path]:
        return [self.desktop_file] + [self.icon_file(size) for size in ICON_SIZES]

    def contents(self) -> dict[Path, bytes]:
        """What each file should hold. Drawing the icons needs a QGuiApplication."""
        result = {self.icon_file(size): _png(size) for size in ICON_SIZES}
        result[self.desktop_file] = entry_text(self._command).encode("utf-8")
        return result

    def install(self) -> list[Path]:
        """Writes the files that are missing or differ; returns those."""
        written = []
        for path, content in self.contents().items():
            if path.is_file() and path.read_bytes() == content:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = path.with_name(path.name + ".partial")
            partial.write_bytes(content)
            partial.replace(path)
            written.append(path)
        if written:
            self._refresh_caches()
        return written

    def uninstall(self) -> list[Path]:
        """Removes what `install` wrote; returns what was removed."""
        removed = [path for path in self.paths() if path.exists()]
        for path in removed:
            path.unlink()
        if removed:
            self._refresh_caches()
        return removed

    def _refresh_caches(self) -> None:
        """Tells the desktop to look again, where its tools are installed; it looks by itself eventually."""
        for command in (
            ["update-desktop-database", str(self._data / "applications")],
            ["gtk-update-icon-cache", "--quiet", "--ignore-theme-index", str(self._data / "icons" / "hicolor")],
        ):
            if shutil.which(command[0]):
                subprocess.run(command, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _png(size: int) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not icon_pixmap(size).save(buffer, "PNG"):
        raise OSError(f"Couldn't draw the {size}px icon")
    return buffer.data().data()


def register_at_startup() -> None:
    """Adds or updates the entry on Linux. A failure only costs the dock icon, so it is reported, not raised."""
    if not sys.platform.startswith("linux") or os.environ.get("VEHICLE_GUI_NO_DESKTOP_ENTRY"):
        return
    try:
        DesktopEntry(data_home(), launch_command()).install()
    except OSError as error:
        print(f"Couldn't add Vehicle to the application list: {error}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Add Vehicle to the Linux desktop's application list, with its icon. "
                    "Vehicle also does this itself each time it starts.")
    parser.add_argument("--uninstall", action="store_true", help="remove what was added")
    arguments = parser.parse_args()
    if not sys.platform.startswith("linux"):
        print("This is only needed on Linux.", file=sys.stderr)
        return 1
    # Drawing the icons needs Qt's fonts, but no window.
    app = QGuiApplication(["vehicle-gui-desktop-entry", "-platform", "offscreen"])
    entry = DesktopEntry(data_home(), launch_command())
    if arguments.uninstall:
        paths = entry.uninstall()
        print("Removed:" if paths else "Nothing to remove.", *paths, sep="\n  ")
        print("Vehicle adds them again when it next starts, unless VEHICLE_GUI_NO_DESKTOP_ENTRY is set.")
    else:
        paths = entry.install()
        print("Installed:" if paths else "Already up to date.", *paths, sep="\n  ")
    app.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
