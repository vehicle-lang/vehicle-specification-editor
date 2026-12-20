import os
from fractions import Fraction

import pytest

from vehicle_gui.renderers.rules import BOX_WIDTH, BUILT_IN_HEIGHTS, MAX_HEIGHT, RULES, breaches


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# Code that breaks a rule, the line that breaks it, and how.
BREACHES = [
    ("x = 1\nwhile x:\n    x = 0\n", 2, "a `while` loop"),
    ("import os\nimport subprocess\n", 2, "an import of subprocess"),
    ("open('f')\n", 1, "a call to open"),
    ("import threading\n", 1, "an import of threading"),
    ("import time\ntime.sleep(1)\n", 2, "a call to sleep"),
    ("widget.show()\n", 1, "a call to show"),
    ("box = QMessageBox()\n", 1, "a call to QMessageBox"),
    ("timer = QTimer()\n", 1, "a QTimer without a parent"),
    ("widget.setFixedHeight(400)\n", 1, "a height of 400 pixels"),
    ("widget.setFixedSize(100, 400)\n", 1, "a height of 400 pixels"),
    ("class View:\n    HEIGHT = 400\n", 2, "a height of 400 pixels"),
    ("colour = '#123456'\n", 1, "the colour #123456, which isn't one of the application's"),
    ("colour = Qt.GlobalColor.red\n", 1, "Qt's colour red, which isn't one of the application's"),
    ("import requests\n", 1, "an import of requests"),  # Against the rule on imports, as not in the standard library.
    ("import socket\n", 1, "an import of socket"),
    ("from vehicle_gui.theme.Colors import Colors\n", 1, "an import of vehicle_gui.theme.Colors"),
    ("from vehicle_gui import VariableRenderer, settings\n", 1, "an import of settings from vehicle_gui"),
]


@pytest.mark.parametrize(("code", "line", "what"), BREACHES)
def test_a_check_finds_where_code_breaks_its_rule(code: str, line: int, what: str) -> None:
    assert [(found.breach.line, found.breach.what) for found in breaches(code)] == [(line, what)]


def test_every_rule_that_can_be_checked_has_a_case_that_breaks_it() -> None:
    broken = {found.rule for code, _, _ in BREACHES for found in breaches(code)}
    assert broken == {rule for rule in RULES if rule.check is not None}


def test_code_that_follows_the_rules_breaks_none() -> None:
    code = (
        "import re\nimport numpy as np\nfrom PyQt6.QtCore import QTimer\nfrom vehicle_gui import VariableRenderer\n"
        "timer = QTimer(widget)\nwidget.setFixedHeight(300)\ncolour = '#2F6FEB'\nfor i in range(5):\n    pass\n"
    )
    assert breaches(code) == []
    assert breaches("def broken(:\n") == []  # Code that can't be parsed fails to run instead.


def test_a_breach_is_described_with_its_rule() -> None:
    [found] = breaches("while True:\n    pass\n")
    assert str(found).startswith("Line 1: a `while` loop. The rule: Don't use `while` loops.")


def test_the_built_in_renderers_are_no_taller_than_the_rules_allow() -> None:
    assert all(height <= MAX_HEIGHT for height in BUILT_IN_HEIGHTS)


def test_a_renderer_is_about_as_wide_as_the_prompt_says_in_a_window_of_the_default_size() -> None:
    from PyQt6.QtCore import QCoreApplication
    from PyQt6.QtWidgets import QPlainTextEdit
    from vehicle_lang.common.compiler._haskell.data import DenseTensor
    from vehicle_lang.verification import CounterexampleFound, QuantifiedVariableAssignment, QueryAddress

    from test_verification_results import _property
    from vehicle_gui.renderers.RendererRegistry import RendererRegistry
    from vehicle_gui.shell.MainWindow import MainWindow
    from vehicle_gui.shell.Sidebar import Sidebar
    from vehicle_gui.specification.SpecificationModel import SpecificationModel
    from vehicle_gui.specification.SpecResources import SpecResources
    from vehicle_gui.verification.PropertyResult import PropertyResult
    from vehicle_gui.verification.Status import Status
    from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address
    from vehicle_gui.verification.VerifyPage import VerifyPage
    from vehicle_gui.verification.WitnessRendering import WitnessRendering

    address = scalar_address("p")
    x = {"x": QuantifiedVariableAssignment("Tensor Real [3]", DenseTensor((3,), (Fraction(1), Fraction(2), Fraction(3))))}
    results = VerificationResults()
    results.set_properties([_property("p")])
    results.restore({address: PropertyResult(
        status=Status.FAILS, solver="Marabou", evidence=(CounterexampleFound(QueryAddress(1, address), x),)
    )})
    results.flush()
    page = VerifyPage(results, WitnessRendering(SpecResources(SpecificationModel(), RendererRegistry())))
    # The page is beside the sidebar, filling the rest of the window.
    page.resize(MainWindow.DEFAULT_WIDTH - Sidebar.WIDTH, MainWindow.DEFAULT_HEIGHT)
    page.show()
    page.list.choose(address)
    QCoreApplication.processEvents()

    # Drawn by the Text renderer, which takes the width it is given.
    [drawn] = [view for view in page.findChildren(QPlainTextEdit) if view.objectName() == "VariableValues" and view.isVisible()]
    assert abs(drawn.width() - BOX_WIDTH) <= 40
