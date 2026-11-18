"""Read JSONL at physical LF boundaries without changing Unicode text."""
import json


def iter_jsonl(data: str | bytes):
    """Yield records, permitting one terminal LF and JSON whitespace in CRLF.

    Unicode NEL/line/paragraph separators belong to the JSON string containing
    them. Empty internal records, including a second terminal LF, remain errors.
    """
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    elif not isinstance(data, str):
        raise TypeError("JSONL input must be str or bytes")
    lines = data.split("\n")
    if lines[-1] == "":
        lines.pop()
    for line in lines:
        yield json.loads(line)
