"""Creates the web application."""

import logging

import fastapi
from fastapi import responses as http_responses
from fastapi.middleware import gzip

from src.api import routes
from src.io.schemas import dataset
from src.services import dataset_store

_LOG = logging.getLogger(__name__)


def _unavailable(
    request: fastapi.Request, error: dataset.DatasetUnavailableError
) -> http_responses.JSONResponse:
    del request
    _LOG.warning("Dataset unavailable: %s", error)
    return http_responses.JSONResponse({"code": "dataset_unavailable"}, status_code=503)


def create_app(source: dataset_store.DatasetSource) -> fastapi.FastAPI:
    """Builds the application over a source of data."""
    app = fastapi.FastAPI(title="Coffee and cocoa yield API", version="1.0.0")
    app.state.store = dataset_store.DatasetStore(source)
    app.add_middleware(gzip.GZipMiddleware, minimum_size=1000)
    app.add_exception_handler(dataset.DatasetUnavailableError, _unavailable)
    app.include_router(routes.router)
    return app
