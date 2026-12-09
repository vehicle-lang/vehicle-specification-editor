import os

import pytest

from vehicle_gui.desktop_entry import DesktopEntry


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_desktop_file_names_the_icon_and_window(tmp_path) -> None:
    entry = DesktopEntry(tmp_path, "/venv/bin/vehicle-gui")
    assert len(entry.install()) == len(entry.paths())
    text = entry.desktop_file.read_text()
    assert "Exec=/venv/bin/vehicle-gui" in text
    assert "Icon=vehicle-gui" in text and "StartupWMClass=vehicle-gui" in text
    assert entry.icon_file(256).is_file()
    entry.uninstall()
    assert not any(path.exists() for path in entry.paths())


def test_starting_again_rewrites_only_what_changed(tmp_path) -> None:
    DesktopEntry(tmp_path, "/old/bin/vehicle-gui").install()
    assert DesktopEntry(tmp_path, "/old/bin/vehicle-gui").install() == []
    moved = DesktopEntry(tmp_path, "/new/bin/vehicle-gui")
    assert moved.install() == [moved.desktop_file]
    assert "Exec=/new/bin/vehicle-gui" in moved.desktop_file.read_text()


def test_markers_follow_their_lines_as_the_text_is_edited() -> None:
    from PyQt6.QtGui import QTextCursor

    from vehicle_gui.specification.code_editor import CodeEditor
    from vehicle_gui.specification.LineMarker import LineMarker, MarkerShape

    editor = CodeEditor()
    editor.setPlainText("a\nb\n@property\np : Bool\n")
    marker = LineMarker("p", 4, MarkerShape.CIRCLE, "#000000", "holds", "p holds")
    editor.set_markers([marker])
    cursor = QTextCursor(editor.document())
    cursor.insertText("-- a comment\n")
    assert editor._marker_on(5) == marker
    # Shown again from the same declarations: it stays where the text moved it.
    editor.set_markers([marker])
    assert editor._marker_on(5) == marker and editor._marker_on(4) is None


def test_the_settings_popover_gives_the_settings_saved_or_none_if_cancelled(tmp_path) -> None:
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QWidget

    from vehicle_gui.project.VerifySettings import VerifySettings
    from vehicle_gui.verification.SettingsPopover import SettingsPopover

    solver = tmp_path / "Marabou"
    solver.write_text("")
    window = QWidget()

    popover = SettingsPopover(window, VerifySettings(solver=solver, timeout=60), "spec.vcl")
    QTimer.singleShot(0, popover._accept)
    assert popover.edit(window) == VerifySettings(solver=solver, timeout=60)

    popover = SettingsPopover(window, VerifySettings(solver=solver), "spec.vcl")
    QTimer.singleShot(0, popover.hide)  # As when clicking outside it.
    assert popover.edit(window) is None

    popover = SettingsPopover(window, VerifySettings(solver=tmp_path / "missing"), "spec.vcl")
    QTimer.singleShot(0, popover._accept)  # Refused: the solver isn't there.
    QTimer.singleShot(10, popover.hide)
    assert popover.edit(window) is None



def test_a_crash_reading_the_saved_file_is_announced_not_raised(monkeypatch, tmp_path) -> None:
    from vehicle_lang.error import VehicleInternalError

    import vehicle_gui.specification.SpecificationModel as specification_model

    def crash(_path):
        raise VehicleInternalError("Error: Malformed type class operation")

    monkeypatch.setattr(specification_model.vcl, "list_entities", crash)
    model = specification_model.SpecificationModel()
    crashes = []
    model.signals.reading_crashed.connect(lambda error: crashes.append(error.message))
    model.set_specification_path(tmp_path / "spec.vcl")
    model.read_summary()
    assert crashes == ["Error: Malformed type class operation"]
    assert model.summary is None and model.errors == []
