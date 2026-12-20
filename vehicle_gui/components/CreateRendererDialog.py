from typing import Optional

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.candidate import Failed, Passed, check_candidate, draw, problems_for_llm, samples_for
from vehicle_gui.renderers.renderer_prompt import renderer_prompt
from vehicle_gui.theme.stylesheet import mono_font, set_style_property


class CreateRendererDialog(QDialog):
    """
    Creates a renderer for a type with the help of an LLM: the user describes
    what to draw, copies a prompt for the LLM, pastes its code back in, and
    tests it, which loads it and tries drawing values of the type. A renderer
    that passes can be saved, which adds it to the renderers; `created` is then its name.
    """

    def __init__(
        self,
        registry: RendererRegistry,
        type_name: str,
        type_text: str,
        example: Optional[np.ndarray],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("CreateRendererDialog")
        self.setWindowTitle("Create a renderer")
        self.resize(760, 860)
        self._registry = registry
        self._type_name = type_name
        self._type_text = type_text
        self._example = example
        self._samples = samples_for(type_text, example)
        self._result: Optional[Passed | Failed] = None
        self.created: Optional[str] = None

        self.description = QPlainTextEdit()
        self.description.setObjectName("DialogText")
        self.description.setPlaceholderText(
            "e.g. A pendulum at angle x[0] radians from vertical, with its angular velocity x[1] as an arrow"
        )
        self.description.setFixedHeight(76)
        self.copy_prompt = _button("Copy prompt", "secondary", self._copy_prompt)
        self._copied = _hint("")

        self.code = QPlainTextEdit()
        self.code.setObjectName("DialogText")
        self.code.setFont(mono_font(13))
        self.code.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.code.setPlaceholderText("Paste the LLM's reply here")
        self.code.setMinimumHeight(120)
        self.code.textChanged.connect(self._forget_test)
        self.test = _button("Test", "secondary", self._test)

        self.outcome = QLabel()
        self.outcome.setObjectName("CandidateOutcome")
        self.outcome.setWordWrap(True)
        self.outcome.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._details = QPlainTextEdit()
        self._details.setObjectName("DialogText")
        self._details.setFont(mono_font(12))
        self._details.setReadOnly(True)
        self._details.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._details.setFixedHeight(150)
        self.breaches = QLabel()
        self.breaches.setObjectName("CandidateBreaches")
        self.breaches.setWordWrap(True)
        self.breaches.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.copy_problems = _button("Copy problems for the LLM", "secondary", self._copy_problems)
        self._preview = QScrollArea()
        self._preview.setObjectName("RendererPreview")
        self._preview.setWidgetResizable(True)
        self._preview.setMinimumHeight(120)

        self.save = _button("Save renderer", "primary", self._save)
        cancel = _button("Cancel", "secondary", self.reject)

        title = QLabel(f"Create a renderer for {type_name}")
        title.setObjectName("DialogTitle")
        layout = QVBoxLayout(self)
        # Never smaller than what it shows, so that nothing overlaps.
        layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetMinimumSize)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        if type_text != type_name:
            type_label = QLabel(type_text)
            type_label.setFont(mono_font(13))
            type_label.setObjectName("SettingsHint")
            layout.addWidget(type_label)
        layout.addWidget(_hint(
            "An LLM, such as Claude, can write the renderer for you. Describe what it should draw, copy "
            "the prompt into the LLM's chat, and paste its reply below. Testing then loads the renderer "
            "and tries drawing values of this type with it."
        ))

        layout.addSpacing(6)
        layout.addWidget(_step("1. Describe what it should draw"))
        layout.addWidget(self.description)
        layout.addLayout(_row(self.copy_prompt, self._copied))

        layout.addSpacing(6)
        layout.addWidget(_step("2. Paste the code the LLM writes"))
        layout.addWidget(self.code, 1)
        layout.addWidget(_hint(
            "Testing runs the code inside this application, with your permissions. "
            "Read it first if you aren't sure what it does."
        ))
        layout.addLayout(_row(self.test))

        layout.addSpacing(6)
        layout.addWidget(self.outcome)
        layout.addWidget(self._details)
        layout.addWidget(self.breaches)
        layout.addLayout(_row(self.copy_problems))
        layout.addWidget(self._preview, 1)

        layout.addSpacing(6)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(self.save)
        layout.addLayout(buttons)

        self._forget_test()

    # The prompt

    def prompt(self) -> str:
        return renderer_prompt(
            self.description.toPlainText(), self._type_name, self._type_text, self._example, self._registry.names()
        )

    def _copy_prompt(self) -> None:
        QApplication.clipboard().setText(self.prompt())
        self._copied.setText("Copied. Paste it into the LLM's chat.")

    # Testing

    def _test(self) -> None:
        result = check_candidate(self.code.toPlainText(), self._type_text, self._samples, self._registry)
        self._result = result
        if isinstance(result, Failed):
            self._show_failure(result)
        else:
            self._show_pass(result)
        if result.breaches:
            listed = "\n".join(f"• Line {found.breach.line}: {found.breach.what}." for found in result.breaches)
            self.breaches.setText(f"It breaks some of the prompt's rules, which may cause problems:\n{listed}")
            self.breaches.show()
        self.copy_problems.setVisible(isinstance(result, Failed) or bool(result.breaches))

    def _show_failure(self, failed: Failed) -> None:
        self._show_outcome("failed", f"Failed: {failed.check}.")
        self._details.setPlainText(failed.details)
        self._details.show()

    def _show_pass(self, passed: Passed) -> None:
        name = passed.renderer.name()
        if self._samples:
            tried = ", ".join(sample.description for sample in self._samples)
            self._show_outcome("passed", (
                f"“{name}” passed: it drew {tried} without failing. "
                f"Below, it draws {self._samples[0].description}."
            ))
            self._preview.setWidget(draw(passed.renderer, self._samples[0].value))
            self._preview.show()
        else:
            self._show_outcome(
                "passed",
                f"“{name}” loads and says it can draw {self._type_text}, but it hasn't been tried, "
                "as the shape of its values can't be told.",
            )
        self.save.setEnabled(True)

    def _show_outcome(self, outcome: str, text: str) -> None:
        self.outcome.setText(text)
        set_style_property(self.outcome, "outcome", outcome)
        self.outcome.show()

    def _forget_test(self) -> None:
        """The code changed, so must be tested again before it is saved."""
        self._result = None
        self.save.setEnabled(False)
        for widget in (self.outcome, self._details, self.breaches, self.copy_problems, self._preview):
            widget.hide()
        self._preview.takeWidget()
        self.test.setEnabled(bool(self.code.toPlainText().strip()))

    def _copy_problems(self) -> None:
        if self._result is not None:
            QApplication.clipboard().setText(problems_for_llm(self._result))

    # Saving

    def _save(self) -> None:
        passed = self._result
        if not isinstance(passed, Passed):
            return
        try:
            self._registry.install(passed.renderer, passed.source)
        except (OSError, ValueError) as error:
            self._show_failure(Failed("Saving the renderer", str(error)))
            self.save.setEnabled(False)
            return
        self.created = passed.renderer.name()
        self.accept()


def _button(text: str, variant: str, clicked) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", variant)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(clicked)
    return button


def _step(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("DialogStep")
    return label


def _hint(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("SettingsHint")
    label.setWordWrap(True)
    return label


def _row(*widgets: QWidget) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(10)
    for widget in widgets:
        row.addWidget(widget)
    row.addStretch(1)
    return row
