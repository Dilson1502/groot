"""Create the web application."""

import http
import logging

import fastapi
from fastapi import responses as http_responses
from fastapi.middleware import gzip

from src.api import routes
from src.io.schemas import dataset
from src.services import catalog
from src.services import dataset_store

_LOG = logging.getLogger(__name__)
_TITLE = "Coffee and cocoa yield API"
_VERSION = "1.0.0"
_UNAVAILABLE_CODE = "dataset_unavailable"
# Send the responses that are smaller than this without compression.
_MIN_COMPRESSED_BYTES = 1000


def _answer_unavailable(
    request: fastapi.Request, error: Exception
) -> http_responses.JSONResponse:
    """Answer the requests that arrive while there is no dataset.

    Args:
        request: Request received.
        error: What failed.

    Returns:
        Response with status 503.
    """
    del request
    _LOG.warning("Dataset unavailable: %s", error)
    return http_responses.JSONResponse(
        {"code": _UNAVAILABLE_CODE},
        status_code=http.HTTPStatus.SERVICE_UNAVAILABLE,
    )


def create_app(source: dataset_store.DatasetSource) -> fastapi.FastAPI:
    """Build the application.

    Args:
        source: Where the dataset comes from.

    Returns:
        The application.
    """
    app = fastapi.FastAPI(title=_TITLE, version=_VERSION)
    app.state.store = dataset_store.DatasetStore(source)
    app.state.catalog = catalog.Catalog()
    app.add_middleware(gzip.GZipMiddleware, minimum_size=_MIN_COMPRESSED_BYTES)
    app.add_exception_handler(
        dataset.DatasetUnavailableError, _answer_unavailable
    )
    app.include_router(routes.router)
    return app
