"""Backend settings, read from the environment."""

import dataclasses
import os


@dataclasses.dataclass(frozen=True)
class Settings:
    """Backend settings.

    Attributes:
        database_url: Address of Postgres, with the credentials.
    """

    database_url: str = dataclasses.field(repr=False)


def from_environment() -> Settings:
    """Reads DATABASE_URL. There is no default on purpose.

    Returns:
        The settings.

    Raises:
        KeyError: If the variable is not set.
    """
    return Settings(database_url=os.environ["DATABASE_URL"])
