"""The shapes of tensor types, read from how they are written. A stop-gap until `vehicle_lang` gives structured types."""

import re
from typing import Mapping, Optional

_TENSOR = re.compile(r"Tensor\s+\w+\s+\[([\d,\s]*)\]")
_VECTOR = re.compile(r"Vector\s+(.+?)\s+(\d+)")
_SCALAR = re.compile(r"Real|Rat|Nat|Int|Bool|Index\s+\d+")


def tensor_shape(type_text: str, synonyms: Mapping[str, str] = {}) -> Optional[tuple[int, ...]]:
    """
    The shape of values of the type, e.g. (28, 28) for "Tensor Real [28, 28]",
    () for a number, or None if it can't be told. `synonyms` gives the text
    of the type synonyms the type may refer to.
    """
    text = type_text.strip()
    while text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    if text in synonyms:
        return tensor_shape(synonyms[text], {name: t for name, t in synonyms.items() if name != text})
    if match := _TENSOR.fullmatch(text):
        return tuple(int(size) for size in match.group(1).split(",") if size.strip())
    if match := _VECTOR.fullmatch(text):
        element = tensor_shape(match.group(1), synonyms)
        return None if element is None else (int(match.group(2)),) + element
    if _SCALAR.fullmatch(text):
        return ()
    return None
