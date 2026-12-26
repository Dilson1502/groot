"""Languages of the research document.

The code has the English texts. A language gives its version of each one, and
writes the numbers in its own format, so the figures of every version are the
same.
"""

from collections.abc import Mapping
import dataclasses
import logging
import pathlib
from typing import Protocol

from src.services.publishing.report import spanish

_LOG = logging.getLogger(__name__)
_FOLDER = pathlib.Path(__file__).parent
_DECIMAL_COMMA = str.maketrans(",.", ".,")


class Language(Protocol):
    """Writes the texts and the numbers of a document."""

    @property
    def template(self) -> pathlib.Path:
        """File with the text of the research."""

    def say(self, text: str, **values: object) -> str:
        """Gives a text of the code in this language.

        Args:
            text: English text, with the names of the values in braces.
            **values: Values to fill in, already in this language.

        Returns:
            The filled text.
        """

    def name(self, name: str) -> str:
        """Gives a name of the tables, such as a crop, in this language.

        Args:
            name: English name.

        Returns:
            The name.
        """

    def figure(self, text: str) -> str:
        """Writes a number with the marks of this language.

        Args:
            text: Number such as "21,279" or "0.08".

        Returns:
            The number.
        """


class English:
    """The language of the code, which needs no changes."""

    template = _FOLDER / "research.md"

    def say(self, text: str, **values: object) -> str:
        """Fills in a text. See `Language.say`.

        Args:
            text: English text.
            **values: Values to fill in.

        Returns:
            The filled text.
        """
        return text.format(**values)

    def name(self, name: str) -> str:
        """Keeps a name. See `Language.name`.

        Args:
            name: English name.

        Returns:
            The same name.
        """
        return name

    def figure(self, text: str) -> str:
        """Keeps a number. See `Language.figure`.

        Args:
            text: Number.

        Returns:
            The same number.
        """
        return text


@dataclasses.dataclass(frozen=True)
class Spanish:
    """Spanish of Colombia, with a point for thousands and a decimal comma.

    A text without translation stays in English and is logged. The tests fail
    then, but a long analysis is not lost.

    Attributes:
        texts: Spanish version of each English text.
        names: Spanish version of each English name.
        template: File with the text of the research.
    """

    texts: Mapping[str, str] = dataclasses.field(
        default_factory=lambda: spanish.TEXTS
    )
    names: Mapping[str, str] = dataclasses.field(
        default_factory=lambda: spanish.NAMES
    )
    template: pathlib.Path = _FOLDER / "research.es.md"

    def say(self, text: str, **values: object) -> str:
        """Translates and fills in a text. See `Language.say`.

        Args:
            text: English text.
            **values: Values to fill in, already in Spanish.

        Returns:
            The filled text.
        """
        return self._find(self.texts, text).format(**values)

    def name(self, name: str) -> str:
        """Translates a name. See `Language.name`.

        Args:
            name: English name.

        Returns:
            The Spanish name.
        """
        return self._find(self.names, name)

    def figure(self, text: str) -> str:
        """Swaps the marks of a number. See `Language.figure`.

        Args:
            text: Number such as "21,279" or "0.08".

        Returns:
            The number, such as "21.279" or "0,08".
        """
        return text.translate(_DECIMAL_COMMA)

    def _find(self, versions: Mapping[str, str], text: str) -> str:
        """Looks for the Spanish version of a text.

        Args:
            versions: Spanish version of each English text.
            text: English text.

        Returns:
            The Spanish version, or the English text when there is none.
        """
        if text not in versions:
            _LOG.warning("without Spanish version: %s", text)
        return versions.get(text, text)


ENGLISH: Language = English()
SPANISH: Language = Spanish()
