"""
The framing of Language Server Protocol messages: each is a JSON object,
preceded by a `Content-Length` header giving its size in bytes.
"""


class MessageReader:
    """
    Collects the bytes a server writes, and returns the body of each message
    once all of it has arrived. (pygls frames the messages it sends itself,
    but only reads them in an asyncio loop.)
    """

    _SEPARATOR = b"\r\n\r\n"

    def __init__(self) -> None:
        self._buffer = b""

    def feed(self, data: bytes) -> list[bytes]:
        self._buffer += data
        bodies = []
        while (body := self._take_body()) is not None:
            bodies.append(body)
        return bodies

    def _take_body(self) -> bytes | None:
        header_end = self._buffer.find(self._SEPARATOR)
        if header_end < 0:
            return None
        length = _content_length(self._buffer[:header_end])
        body_start = header_end + len(self._SEPARATOR)
        if len(self._buffer) < body_start + length:
            return None
        body = self._buffer[body_start:body_start + length]
        self._buffer = self._buffer[body_start + length:]
        return body


def _content_length(header: bytes) -> int:
    for line in header.decode("ascii").split("\r\n"):
        name, _, value = line.partition(":")
        if name.strip().lower() == "content-length":
            return int(value)
    raise ValueError(f"Message header without a Content-Length: {header!r}")
