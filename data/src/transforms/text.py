"""Text normalization."""

import unicodedata


def normalize_name(name: str) -> str:
    """Removes accents, symbols and repeated spaces, to match names across sources."""
    plain = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in plain.upper()).split())
