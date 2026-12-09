from dataclasses import dataclass


@dataclass(frozen=True)
class SemanticToken:
    """A piece of text that the server says how to colour. Lines and columns count from 0."""

    line: int
    start: int
    length: int
    type: str  # One of the token types of the server's legend, e.g. "keyword" or "type".


def decode_tokens(data: list[int], token_types: list[str]) -> list[SemanticToken]:
    """
    Reads the Language Server Protocol's encoding of semantic tokens: five
    numbers each, giving its line relative to the previous token's, its
    start (relative to the previous token's if on the same line), its
    length, its type as an index into the legend, and its modifiers.
    """
    tokens = []
    line = start = 0
    for index in range(0, len(data) - 4, 5):
        line_delta, start_delta, length, type_index, _modifiers = data[index:index + 5]
        line += line_delta
        start = start + start_delta if line_delta == 0 else start_delta
        if 0 <= type_index < len(token_types):
            tokens.append(SemanticToken(line, start, length, token_types[type_index]))
    return tokens
