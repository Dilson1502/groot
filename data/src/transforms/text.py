"""Normalize texts."""

import functools
import unicodedata


# Remember the answers: the sources repeat a few names in many rows.
@functools.cache
def normalize_name(name: str) -> str:
    """Simplify a name to match it across sources.

    Args:
        name: Name of a place.

    Returns:
        The name in capitals, without accents, symbols or repeated spaces.
    """
    plain = (
        unicodedata
        .normalize("NFKD", str(name))
        .encode("ascii", "ignore")
        .decode()
    )
    return " ".join(
        "".join(c if c.isalnum() else " " for c in plain.upper()).split()
    )
