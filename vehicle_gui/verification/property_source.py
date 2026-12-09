import re
from typing import Optional


def property_source(text: str, name: str, declaration_line: int) -> Optional[str]:
    """
    The body of a property's definition, on one line: the text after `=` in
    `name ... = body`, the first definition of `name` at or after its
    declaration (counted from 1), with any indented lines that continue it.
    """
    lines = text.splitlines()
    definition = re.compile(rf"^{re.escape(name)}\b[^=:]*=(?!=)(.*)$")
    for number in range(max(declaration_line - 1, 0), len(lines)):
        match = definition.match(lines[number])
        if match is None:
            continue
        parts = [match.group(1)]
        for line in lines[number + 1:]:
            if not line.strip() or not line[0].isspace():
                break
            parts.append(line)
        return " ".join(" ".join(parts).split())
    return None
