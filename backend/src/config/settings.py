"""Read the backend settings from the environment."""

import dataclasses
import os

_DATABASE_URL = "DATABASE_URL"


@dataclasses.dataclass(frozen=True)
class Settings:
    """Hold the backend settings.

    Attributes:
        database_url: Address of Postgres, with the credentials.
    """

    database_url: str = dataclasses.field(repr=False)


def read_from_environment() -> Settings:
    """Read DATABASE_URL. There is no default on purpose.

    Returns:
        The settings.

    Raises:
        KeyError: If the variable is not set.
    """
    return Settings(database_url=os.environ[_DATABASE_URL])
