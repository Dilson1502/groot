"""Writes JSON files."""

import json
import pathlib


def write(
    path: pathlib.Path, content: object, indent: int | None = None
) -> None:
    """Writes UTF-8 JSON; compact unless an indent is given.

    Args:
        path: Output file.
        content: Data to write.
        indent: Spaces of each level, or None for compact JSON.
    """
    separators = None if indent else (",", ":")
    text = json.dumps(
        content,
        ensure_ascii=False,
        indent=indent,
        separators=separators,
        allow_nan=False,
    )
    path.write_text(text, encoding="utf-8", newline="\n")
