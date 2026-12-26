"""Check that the repository is written in English.

It looks for frequent Spanish words in the names and the content of the files
that Git tracks. The names that the Colombian sources use for their columns and
values are only allowed in the modules that query and read those sources. The
Spanish texts of the page and of the research article are only allowed in their
own files.
"""

import pathlib
import re
import subprocess
import sys

_SPANISH = re.compile(
    r"\b(a[nñ]os?|aporte|archivos?|clima|con|cosecha|cuando|cultivos?|datos|"
    r"departamentos?|desde|esta|este|funci[oó]n|hasta|historial|lluvia|"
    r"m[aá]s|modelos?|municipios?|muy|para|pero|por|porque|precio|"
    r"producci[oó]n|promedio|que|regla|rendimientos?|resultados|seg[uú]n|sin|"
    r"sobre|suelos?|tambi[eé]n|todos?|ubicaci[oó]n|una|vecinos?)\b",
    re.IGNORECASE,
)
# Allow the modules that query or read sources published in Spanish, their
# tests, and the Spanish texts of the page and of the research article.
_ALLOWED = (
    "data/src/clients/sources/",
    "data/src/io/readers/",
    "data/src/services/publishing/report/research.es.md",
    "data/src/services/publishing/report/spanish.py",
    "data/tests/test_downloader.py",
    "docs/RESEARCH.es.md",
    "frontend/src/i18n/es.js",
    "scripts/article_sections.json",
    "scripts/check_language.py",
)
_SKIPPED_SUFFIXES = {".parquet", ".svg", ".woff2"}
# Ignore names that are not Spanish text: a portal and the sine function.
_NAMES = re.compile(r"datos\.gov\.co|\b(np|math)\.sin\b")


def _list_tracked_files() -> list[pathlib.Path]:
    """List the files that Git tracks or would track.

    Returns:
        Paths relative to the root.
    """
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    output = subprocess.run(command, check=True, capture_output=True, text=True)
    paths = (pathlib.Path(line) for line in output.stdout.splitlines())
    return [path for path in paths if path.is_file()]


def _find_spanish(path: pathlib.Path) -> list[str]:
    """Find Spanish words in a file.

    Args:
        path: File to check.

    Returns:
        One message per line with any.
    """
    messages = []
    name = path.as_posix()
    if _SPANISH.search(re.sub(r"[/_.-]", " ", name)):
        messages.append(f"{name}: the name is in Spanish")
    if name.startswith(_ALLOWED) or path.suffix in _SKIPPED_SUFFIXES:
        return messages
    text = path.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        plain = _NAMES.sub("", line).replace("_", " ")
        if found := _SPANISH.search(plain):
            messages.append(f"{name}:{number}: “{found.group()}”")
    return messages


def main() -> None:
    """Print every finding and fail when there is any."""
    messages = [
        m for path in _list_tracked_files() for m in _find_spanish(path)
    ]
    if messages:
        print("\n".join(messages))
        sys.exit(f"{len(messages)} lines or names in Spanish")


if __name__ == "__main__":
    main()
