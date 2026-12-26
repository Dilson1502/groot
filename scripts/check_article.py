"""Tell whether the research article fell behind the code or its translation.

`article_sections.json` lists each section of the article, the folders that it
describes and two digests: the folders when the section was last reviewed, and
the English text when it was last translated.

    check_article.py                    fails when a translation is behind.
    check_article.py pending            lists the sections to review.
    check_article.py accept             records that both are up to date.

A change in the folders does not always change what the article says, so it is
only listed: a person or the `update-article` skill decides.
"""

import argparse
from collections.abc import Iterable
import hashlib
import json
import pathlib
import re
import subprocess
import sys
from typing import TypedDict

_SECTIONS = pathlib.Path("scripts/article_sections.json")
_DIGITS = 16
_TEXTS = pathlib.Path("data/src/services/publishing/report")
_ENGLISH = _TEXTS / "research.md"
_SPANISH = _TEXTS / "research.es.md"
_SKILL = "Follow .claude/skills/update-article/SKILL.md"


class Section(TypedDict):
    """Hold what is known about a section of the article.

    Attributes:
        spanish: Its title in the Spanish version.
        paths: Files and folders that it describes.
        reviewed: Digest of the paths when the text was last reviewed.
        translated: Digest of the English text when it was last translated.
    """

    spanish: str
    paths: list[str]
    reviewed: str
    translated: str


def _compute_digest(parts: Iterable[bytes]) -> str:
    """Summarize some contents, whatever their line endings.

    Args:
        parts: Contents, in order.

    Returns:
        First digits of the hexadecimal digest.
    """
    digest = hashlib.sha256()
    for part in parts:
        digest.update(hashlib.sha256(part.replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()[:_DIGITS]


def _split(path: pathlib.Path) -> dict[str, str]:
    """Split a version of the article by its second level titles.

    Args:
        path: Text of the article.

    Returns:
        Text of each section, by title, in order.
    """
    text = path.read_text(encoding="utf-8")
    _, *pieces = re.split(r"^## ", text, flags=re.MULTILINE)
    pairs = (piece.split("\n", 1) for piece in pieces)
    return {title.strip(): body.strip() for title, body in pairs}


def _list_files(path: str) -> list[pathlib.Path]:
    """List the files that Git tracks or would track in a path.

    Args:
        path: File or folder, relative to the root.

    Returns:
        Its files, in order.
    """
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    output = subprocess.run(
        [*command, "--", path], check=True, capture_output=True, text=True
    )
    files = (pathlib.Path(line) for line in output.stdout.splitlines())
    return sorted({file for file in files if file.is_file()})


def _summarize_files(section: Section) -> str:
    """Summarize the files that a section describes.

    Args:
        section: Section of the article.

    Returns:
        Their digest.
    """
    files = [file for path in section["paths"] for file in _list_files(path)]
    return _compute_digest(
        part
        for file in files
        for part in (file.as_posix().encode(), file.read_bytes())
    )


def _find_problems(
    sections: dict[str, Section], english: dict[str, str], spanish: list[str]
) -> list[str]:
    """Find what makes the list useless or the translation old.

    Args:
        sections: Known sections, by English title.
        english: Text of each English section.
        spanish: Titles of the Spanish version.

    Returns:
        One message per problem.
    """
    if list(sections) != list(english):
        return [f"{_SECTIONS} does not have the titles of {_ENGLISH}"]
    if [section["spanish"] for section in sections.values()] != spanish:
        return [f"{_SECTIONS} does not have the titles of {_SPANISH}"]
    missing = [
        f"{title}: {path} does not exist"
        for title, section in sections.items()
        for path in section["paths"]
        if not _list_files(path)
    ]
    behind = [
        f"{title}: changed in English after its translation"
        for title, section in sections.items()
        if section["translated"] != _compute_digest([english[title].encode()])
    ]
    return missing + behind


def _list_pending(sections: dict[str, Section]) -> list[str]:
    """List the sections whose folders changed since their last review.

    Args:
        sections: Known sections, by English title.

    Returns:
        One message per section.
    """
    return [
        f"{title}: {', '.join(section['paths'])}"
        for title, section in sections.items()
        if section["reviewed"] != _summarize_files(section)
    ]


def _accept(sections: dict[str, Section], english: dict[str, str]) -> None:
    """Record the current digests of every section.

    Args:
        sections: Known sections, by English title.
        english: Text of each English section.
    """
    for title, section in sections.items():
        section["reviewed"] = _summarize_files(section)
        section["translated"] = _compute_digest([english[title].encode()])
    text = json.dumps(sections, indent=2, ensure_ascii=False)
    _SECTIONS.write_text(text + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    """Run the action of the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="check",
        choices=("check", "pending", "accept"),
    )
    action = parser.parse_args().action
    sections: dict[str, Section] = json.loads(
        _SECTIONS.read_text(encoding="utf-8")
    )
    english = _split(_ENGLISH)
    problems = _find_problems(sections, english, list(_split(_SPANISH)))
    if action == "pending":
        if pending := _list_pending(sections):
            print("The code changed under these sections of the article:")
            print("\n".join(pending))
            print(_SKILL)
        return
    if action == "accept" and list(sections) == list(english):
        _accept(sections, english)
        problems = _find_problems(sections, english, list(_split(_SPANISH)))
    if problems:
        print("\n".join(problems))
        sys.exit(_SKILL)


if __name__ == "__main__":
    main()
