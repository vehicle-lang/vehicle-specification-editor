from dataclasses import dataclass
from typing import Optional

from vehicle_lang.common.compiler.typing import ITP


@dataclass(frozen=True)
class ItpTarget:
    """An interactive theorem prover Vehicle exports to, how its files are named, and how to colour them."""

    itp: ITP
    extension: str  # With the dot, e.g. ".agda".
    file_named_after_module: bool  # Whether the prover only accepts the file if it is named after its module.
    language: str  # Pygments' name for the language, to colour it.

    @property
    def name(self) -> str:
        return self.itp.name


ITP_TARGETS = (
    ItpTarget(ITP.Agda, ".agda", file_named_after_module=True, language="agda"),
    ItpTarget(ITP.Rocq, ".v", file_named_after_module=False, language="rocq"),
    ItpTarget(ITP.Isabelle, ".thy", file_named_after_module=True, language="isabelle"),
    ItpTarget(ITP.Imandra, ".iml", file_named_after_module=False, language="ocaml"),  # IML is OCaml.
)


def itp_target(name: Optional[str]) -> Optional[ItpTarget]:
    """The target of that name, if there is one."""
    return next((target for target in ITP_TARGETS if target.name == name), None)
