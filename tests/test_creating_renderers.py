import os
from pathlib import Path

import numpy as np
import pytest

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.candidate import Failed, Passed, check_candidate, code_in, draw, samples_for
from vehicle_gui.renderers.renderer_prompt import renderer_prompt


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def renderer_code(name: str = "Pendulum", supports: str = "None", render: str = "pass", paint: str = "pass") -> str:
    return f"""
from dataclasses import dataclass

from PyQt6.QtWidgets import QWidget

from vehicle_gui import VariableRenderer
from vehicle_gui.renderers.TextRenderer import TextRenderer  # Imported, so not a new renderer.


@dataclass
class State:
    angle: float = 0.0


class _View(QWidget):
    def paintEvent(self, event):
        {paint}


class Pendulum(VariableRenderer):
    @staticmethod
    def name():
        return {name!r}

    @staticmethod
    def supports_variable_type(variable_type):
        return {supports}

    def __init__(self):
        self._view = _View()
        self._view.resize(40, 40)

    @property
    def widget(self):
        return self._view

    def render(self, data):
        {render}
"""


SAMPLES = samples_for("Tensor Real [2]", np.array([0.5, -1.0]))


def check(code: str, registry: RendererRegistry | None = None) -> Passed | Failed:
    return check_candidate(code, "Tensor Real [2]", SAMPLES, registry or RendererRegistry())


def test_the_code_is_taken_from_a_fenced_block_in_the_reply() -> None:
    assert code_in("Here it is:\n```python\nx = 1\n```\nEnjoy.") == "x = 1\n"
    assert code_in("x = 1") == "x = 1\n"


def test_values_to_try_are_the_example_then_edge_cases_of_its_shape() -> None:
    assert [sample.description for sample in SAMPLES][:2] == ["the counter-example", "all zeros"]
    assert all(sample.value.shape == (2,) for sample in SAMPLES)
    assert [sample.value.shape for sample in samples_for("Tensor Real [3, 4]", None)] == [(3, 4)] * 3
    assert samples_for("Unknown", None) == []


def test_a_renderer_that_draws_every_value_passes() -> None:
    passed = check(renderer_code())
    assert isinstance(passed, Passed) and passed.renderer.name() == "Pendulum"


@pytest.mark.parametrize(
    ("code", "failed_check", "detail"),
    [
        ("", "Finding the code", "no code"),
        ("def broken(:\n", "Running the code", "SyntaxError"),
        ("x = 1\n", "Finding the renderer", "found none"),
        (renderer_code(name="Text"), "Checking its name", "already a renderer called 'Text'"),
        (renderer_code(supports="'Only images'"), "Checking that it can draw Tensor Real [2]", "Only images"),
        (renderer_code(render="raise ValueError('bad value')"), "Drawing the counter-example", "bad value"),
        (renderer_code(render="1 / float(abs(data).sum())"), "Drawing all zeros", "ZeroDivisionError"),
        (renderer_code(paint="raise RuntimeError('cannot paint')"), "Drawing the counter-example", "cannot paint"),
    ],
)
def test_a_failed_check_says_which_and_why(code: str, failed_check: str, detail: str) -> None:
    failed = check(code)
    assert isinstance(failed, Failed)
    assert failed.check == failed_check
    assert detail in failed.details


def test_a_traceback_shows_only_the_new_renderers_lines() -> None:
    failed = check(renderer_code(render="raise ValueError('bad value')"))
    assert isinstance(failed, Failed)
    assert "raise ValueError('bad value')" in failed.details
    assert "candidate.py" not in failed.details


def test_an_installed_renderer_is_offered_at_once_and_loaded_again_next_time(tmp_path: Path) -> None:
    registry = RendererRegistry(tmp_path)
    changes = []
    registry.changed.connect(lambda: changes.append(True))
    passed = check(renderer_code(name="My Pendulum"), registry)
    assert isinstance(passed, Passed)

    file = registry.install(passed.renderer, passed.source)
    assert file == tmp_path / "my_pendulum.py"
    assert changes == [True]
    assert "My Pendulum" in registry.names_for("Tensor Real [2]")
    with pytest.raises(ValueError):
        registry.install(passed.renderer, passed.source)

    again = RendererRegistry(tmp_path)
    assert again.load_errors == [] and "My Pendulum" in again.names()


def test_the_prompt_gives_the_type_the_example_and_the_interface() -> None:
    prompt = renderer_prompt("A pendulum", "State", "Tensor Real [2]", np.array([0.5, -1.0]), ["Text", "Logits"])
    assert "A pendulum" in prompt
    assert "`State`, which is `Tensor Real [2]`" in prompt
    assert "shape (2,)" in prompt and "[0.5 -1]" in prompt
    assert "class VariableRenderer(ABC)" in prompt
    assert "isn't one of these: Text, Logits" in prompt
    big = renderer_prompt("", "Image", "Image", np.zeros((40, 40)), [])
    assert "values from 0 to 0" in big


def test_the_dialog_saves_a_renderer_only_once_it_has_passed(tmp_path: Path) -> None:
    from vehicle_gui.components.CreateRendererDialog import CreateRendererDialog

    registry = RendererRegistry(tmp_path)
    dialog = CreateRendererDialog(registry, "State", "Tensor Real [2]", np.array([0.5, -1.0]))
    assert not dialog.test.isEnabled() and not dialog.save.isEnabled()

    dialog.code.setPlainText(renderer_code(render="raise ValueError('bad value')"))
    dialog.test.click()
    assert not dialog.save.isEnabled() and "Drawing the counter-example" in dialog.outcome.text()

    dialog.code.setPlainText(f"```python\n{renderer_code(name='My Pendulum')}```")
    dialog.test.click()
    assert dialog.save.isEnabled()
    dialog.code.insertPlainText(" ")  # Changed, so it must be tested again.
    assert not dialog.save.isEnabled()
    dialog.test.click()
    dialog.save.click()
    assert dialog.created == "My Pendulum" and "My Pendulum" in registry.names()


def test_deleting_a_file_removes_every_renderer_it_defines(tmp_path: Path, monkeypatch) -> None:
    from vehicle_gui.renderers import RendererRegistry as registry_module

    trashed = []
    monkeypatch.setattr(registry_module, "move_to_trash", lambda file: (trashed.append(file), file.unlink()))
    two = renderer_code(name="First") + renderer_code(name="Second").replace("class Pendulum", "class Other")
    (tmp_path / "two.py").write_text(two)
    registry = RendererRegistry(tmp_path)
    passed = check(renderer_code(name="Mine"), registry)
    assert isinstance(passed, Passed)
    mine = registry.install(passed.renderer, passed.source)

    assert {file: sorted(names) for file, names in registry.custom_files().items()} == {
        tmp_path / "two.py": ["First", "Second"], mine: ["Mine"]
    }
    assert [option.custom for option in registry.options_for("Tensor Real [2]")][:2] == [False, False]
    changes = []
    registry.changed.connect(lambda: changes.append(True))
    registry.remove_file(tmp_path / "two.py")
    assert trashed == [tmp_path / "two.py"] and changes == [True]
    assert "First" not in registry.names() and "Second" not in registry.names() and "Mine" in registry.names()
    assert type(registry.create("First")).__name__ == "TextRenderer"


def test_a_file_that_cannot_be_trashed_keeps_its_renderers(tmp_path: Path, monkeypatch) -> None:
    from vehicle_gui.renderers import RendererRegistry as registry_module

    def refuse(file):
        raise OSError("no trash")

    monkeypatch.setattr(registry_module, "move_to_trash", refuse)
    (tmp_path / "mine.py").write_text(renderer_code(name="Mine"))
    registry = RendererRegistry(tmp_path)
    with pytest.raises(OSError):
        registry.remove_file(tmp_path / "mine.py")
    assert "Mine" in registry.names()


def test_the_custom_renderers_window_deletes_a_renderer_once_the_user_is_sure(tmp_path: Path, monkeypatch) -> None:
    from PyQt6.QtWidgets import QPushButton
    from vehicle_gui.components.CustomRenderersDialog import CustomRenderersDialog
    from vehicle_gui.renderers import RendererRegistry as registry_module

    monkeypatch.setattr(registry_module, "move_to_trash", lambda file: file.unlink())
    (tmp_path / "mine.py").write_text(renderer_code(name="Mine"))
    registry = RendererRegistry(tmp_path)
    dialog = CustomRenderersDialog(registry)
    answers = [False, True]
    asked = []
    monkeypatch.setattr(dialog, "confirm_delete", lambda file, names: (asked.append(names), answers.pop(0))[1])

    def delete_button() -> QPushButton:
        [button] = [b for b in dialog.findChildren(QPushButton) if b.text() == "Delete…" and b.isVisibleTo(dialog)]
        return button

    delete_button().click()
    assert asked == [["Mine"]] and "Mine" in registry.names()
    delete_button().click()
    assert "Mine" not in registry.names() and not (tmp_path / "mine.py").exists()
    assert not [b for b in dialog.findChildren(QPushButton) if b.text() == "Delete…" and b.isVisibleTo(dialog)]


def test_a_file_that_could_not_be_loaded_can_be_deleted_too(tmp_path: Path, monkeypatch) -> None:
    from PyQt6.QtWidgets import QLabel, QPushButton
    from vehicle_gui.components.CustomRenderersDialog import CustomRenderersDialog
    from vehicle_gui.renderers import RendererRegistry as registry_module

    monkeypatch.setattr(registry_module, "move_to_trash", lambda file: file.unlink())
    (tmp_path / "broken.py").write_text("raise ValueError('oops')\n")
    registry = RendererRegistry(tmp_path)
    dialog = CustomRenderersDialog(registry)
    labels = [label.text() for label in dialog.findChildren(QLabel) if label.isVisibleTo(dialog)]
    assert "broken.py" in labels and "Couldn't be loaded: oops" in labels

    asked = []
    monkeypatch.setattr(dialog, "confirm_delete", lambda file, names: (asked.append((file, names)), True)[1])
    [delete] = [b for b in dialog.findChildren(QPushButton) if b.text() == "Delete…" and b.isVisibleTo(dialog)]
    delete.click()
    assert asked == [(tmp_path / "broken.py", [])]
    assert registry.load_errors == [] and not (tmp_path / "broken.py").exists()


def test_the_prompts_example_renderer_passes_the_checks_and_follows_every_rule() -> None:
    from vehicle_gui.renderers.renderer_prompt import example_source

    samples = samples_for("Tensor Real [5]", np.array([1.0, 2.0, 2.0, -3.0, 1e6]))
    passed = check_candidate(example_source(), "Tensor Real [5]", samples, RendererRegistry())
    assert isinstance(passed, Passed) and passed.breaches == ()
    assert draw(passed.renderer, samples[0].value).toolTip().splitlines()[-1] == "[4] 1e+06"
    # Its module's docstring is about the application, not for the LLM.
    assert example_source().startswith("import ")


def test_the_prompt_gives_every_rule_under_its_heading() -> None:
    from vehicle_gui.renderers.rules import sections

    prompt = renderer_prompt("", "Image", "Tensor Real [28, 28]", None, ["Text", "Logits"])
    context = {"type_text": "Tensor Real [28, 28]", "taken_names": "Text, Logits"}
    for heading, rules in sections().items():
        section = prompt[prompt.index(f"## {heading}\n"):]
        for rule in rules:
            assert f"- {rule.text.format(**context)}" in section
    assert 'must return None for "Tensor Real [28, 28]"' in prompt and "isn't one of these: Text, Logits" in prompt


def test_the_dialog_lists_where_the_code_breaks_the_rules_and_copies_them_for_the_llm(tmp_path: Path) -> None:
    from PyQt6.QtWidgets import QApplication
    from vehicle_gui.components.CreateRendererDialog import CreateRendererDialog

    dialog = CreateRendererDialog(RendererRegistry(tmp_path), "State", "Tensor Real [2]", np.array([0.5, -1.0]))
    dialog.code.setPlainText(renderer_code(render="self._view.setStyleSheet('color: #123456')"))
    dialog.test.click()
    assert dialog.save.isEnabled()  # Breaking a rule is reported but doesn't stop it being saved.
    assert not dialog.breaches.isHidden() and "the colour #123456" in dialog.breaches.text()
    dialog.copy_problems.click()
    copied = QApplication.clipboard().text()
    assert "the colour #123456" in copied and "Use only the application's colours" in copied

    from vehicle_gui.renderers.renderer_prompt import example_source

    dialog.code.setPlainText(example_source())
    dialog.test.click()
    assert dialog.save.isEnabled() and dialog.breaches.isHidden() and dialog.copy_problems.isHidden()
