"""
The type of each variable in a witness, which decides how it is drawn.

A stop-gap: `vehicle_lang` doesn't yet say which type a witness variable
has, so it is worked out here from the specification's text. Replace this
when witnesses carry their types (see the plan's API wishlist).
"""

import re
from typing import Iterator, Optional

from vehicle_lang.list import SpecificationSummary, TypeSummary

from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.verification.property_source import property_source


class WitnessTypes:
    """
    Guesses a witness variable's declared type synonym, trying in turn:
    a type written where it is quantified (`forall x : Image`); the type of
    the first argument of a function it is passed to (`validImage x`, with
    `validImage : Image -> Bool`), looking in the property first and then
    the whole specification; and, failing those, the only type of the
    value's shape. A guess must have the value's shape.
    """

    def __init__(self, text: str = "", summary: Optional[SpecificationSummary] = None):
        self._text = text
        self._types = {type_.name: type_ for type_ in summary.types} if summary is not None else {}
        self._synonyms = {type_.name: type_.typeText for type_ in self._types.values()}
        self._lines = {p.name: p.provenance.lineno for p in summary.properties} if summary is not None else {}

    def type_of(self, property_name: str, variable: str, shape: tuple[int, ...]) -> Optional[TypeSummary]:
        for name in self._written_types(property_name, variable):
            type_ = self._types.get(name)
            if type_ is not None and self._shape(type_) == shape:
                return type_
        same_shape = [type_ for type_ in self._types.values() if self._shape(type_) == shape]
        return same_shape[0] if len(same_shape) == 1 else None

    def _written_types(self, property_name: str, variable: str) -> Iterator[str]:
        line = self._lines.get(property_name)
        body = property_source(self._text, property_name, line) if line is not None else None
        var = re.escape(variable)
        annotation = re.compile(rf"\b(?:forall|exists|foreach)\s+\(?{var}\s*:\s*(\w+)")
        application = re.compile(rf"\b(\w+)\s+\(?{var}\b")
        for text in (body or "", self._text):
            for match in annotation.finditer(text):
                yield match.group(1)
            for match in application.finditer(text):
                if (argument := self._first_argument_type(match.group(1))) is not None:
                    yield argument

    def _first_argument_type(self, function: str) -> Optional[str]:
        signature = re.search(rf"^{re.escape(function)}\s*:\s*(\w+)\s*->", self._text, re.MULTILINE)
        return signature.group(1) if signature is not None else None

    def _shape(self, type_: TypeSummary) -> Optional[tuple[int, ...]]:
        return tensor_shape(type_.typeText, self._synonyms)
