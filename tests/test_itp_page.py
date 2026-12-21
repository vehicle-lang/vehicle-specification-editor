import os
import time
from pathlib import Path

import pytest
import vehicle_lang.common.compiler.list as vcl
from vehicle_lang.common.compiler.typing import ITP

from vehicle_gui.itp.ItpTarget import ITP_TARGETS, itp_target
from vehicle_gui.itp.itp_source import itp_source

FIXTURES = Path(__file__).parent / "fixtures"
SPEC = FIXTURES / "windController.vcl"


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _wait_until(app, condition, timeout: float = 30) -> bool:
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            return False
        app.processEvents()
        time.sleep(0.01)
    return True


def test_every_target_is_one_of_vehicles_itps() -> None:
    assert {target.itp for target in ITP_TARGETS} == set(ITP)
    assert itp_target("Agda").extension == ".agda"
    assert itp_target("Nonsense") is None


def test_the_module_is_named_after_the_specification() -> None:
    assert "module windController where" in itp_source(SPEC, ITP.Agda)


def _choose_target(page, name: str) -> None:
    page._picker.setCurrentIndex(page._picker.findData(name))
    page._picker.activated.emit(page._picker.currentIndex())


def test_the_page_shows_the_code_for_the_chosen_prover_and_can_export_it(app) -> None:
    from vehicle_gui.itp.ItpPage import ItpPage

    page = ItpPage()
    page.show()
    page.show_specification(SPEC, vcl.list_entities(SPEC))
    assert not page._export.isEnabled()
    assert _wait_until(app, lambda: page.source is not None)
    assert "open import Vehicle" in page._view.toPlainText() and page._export.isEnabled()

    chosen: list[str] = []
    page.target_changed.connect(chosen.append)
    _choose_target(page, "Isabelle")
    assert chosen == ["Isabelle"]
    assert not page._export.isEnabled()  # While the Isabelle theory is generated.
    assert _wait_until(app, lambda: page.source is not None)
    assert "theory" in page.source

    _choose_target(page, "Agda")
    assert "open import Vehicle" in page.source  # From the cache, at once.
    page.stop()


def test_a_saved_choice_is_shown(app) -> None:
    from vehicle_gui.itp.ItpPage import ItpPage

    page = ItpPage()
    page.show_target("Rocq")
    assert page._picker.currentData() == "Rocq"
    page.show_target("Gone")
    assert page._picker.currentData() == ITP_TARGETS[0].name


def test_the_page_says_why_vehicle_couldnt_export_it(app) -> None:
    from vehicle_gui.itp.ItpPage import ItpPage

    mnist = FIXTURES / "mnist-robustness.vcl"
    page = ItpPage()
    page.show()
    page.show_target("Rocq")  # Doesn't support everything the specification uses.
    page.show_specification(mnist, vcl.list_entities(mnist))
    assert _wait_until(app, lambda: page._body.currentWidget() is page._failure)
    assert not page._export.isEnabled()
    page.stop()


def test_export_saves_the_code_asking_first_if_the_prover_wont_accept_the_name(app, tmp_path, monkeypatch) -> None:
    from PyQt6.QtWidgets import QFileDialog, QMessageBox

    from vehicle_gui.itp.ItpPage import ItpPage

    page = ItpPage()
    page.show()
    page.show_specification(SPEC, vcl.list_entities(SPEC))
    assert _wait_until(app, lambda: page.source is not None)

    suggested: list[str] = []
    target = tmp_path / "windController.agda"

    def save_file_name(_parent, _title, directory, _filter):
        suggested.append(directory)
        return str(target), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", save_file_name)
    page._export.click()
    assert Path(suggested[0]).name == "windController.agda"
    assert target.read_text(encoding="utf-8") == page.source

    asked: list[str] = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args[2]) or QMessageBox.StandardButton.Cancel)
    target = tmp_path / "other.agda"
    page._export.click()
    assert asked and not target.exists()
    page.stop()
