"""Start the application for the server: uvicorn src.main:app."""

from src.api import application
from src.config import settings
from src.io.readers import postgres

app = application.create_app(
    postgres.PostgresReader(settings.read_from_environment().database_url)
)
