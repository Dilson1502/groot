"""HTTP routes. They only translate between HTTP and the services."""

from typing import Annotated

import fastapi

from src.io.schemas import dataset
from src.io.schemas import responses
from src.services import catalog
from src.services import dataset_store
from src.services import site_assessment

router = fastapi.APIRouter(prefix="/api/v1")

# Without limits on purpose: the validation explains what is wrong with each
# site.
_Degrees = Annotated[float, fastapi.Body(allow_inf_nan=False)]
_Crop = Annotated[dataset.Crop, fastapi.Body()]
_Code = Annotated[str | None, fastapi.Body()]


def _current_dataset(request: fastapi.Request) -> dataset.Dataset:
    """Gives the current dataset to the routes.

    Args:
        request: Request received.

    Returns:
        The dataset.
    """
    store: dataset_store.DatasetStore = request.app.state.store
    return store.get()


_Data = Annotated[dataset.Dataset, fastapi.Depends(_current_dataset)]


@router.get("/health")
def health(data: _Data) -> responses.Health:
    """Answers only when the dataset can be read.

    Args:
        data: Current dataset.

    Returns:
        The state of the service.
    """
    del data
    return responses.Health("ok")


@router.get("/metadata")
def metadata(data: _Data) -> dataset.Metadata:
    """Returns periods, validation results, sources and country outline.

    Args:
        data: Current dataset.

    Returns:
        The metadata.
    """
    return data.metadata


@router.get("/municipalities")
def municipalities(
    request: fastapi.Request, data: _Data
) -> list[responses.MunicipalitySummary]:
    """Returns the municipalities with their coordinates, crops and zones.

    Args:
        request: Request received.
        data: Current dataset.

    Returns:
        One entry per municipality.
    """
    municipality_catalog: catalog.Catalog = request.app.state.catalog
    return municipality_catalog.list_municipalities(data)


# POST, although it changes nothing: servers log the addresses, and the
# coordinates may point to someone's land. The body is not logged.
@router.post("/assessment")
def assessment(
    data: _Data,
    lat: _Degrees,
    lon: _Degrees,
    crop: _Crop,
    municipality: _Code = None,
) -> responses.SiteAssessment | responses.InvalidSite:
    """Returns what happened around a site for a crop.

    Args:
        data: Current dataset.
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.
        crop: Crop.
        municipality: Code of the municipality of the site. Without it, the one
            with the nearest seat is used.

    Returns:
        The assessment, or why the site cannot be assessed.
    """
    return site_assessment.assess(
        dataset.Point(lat, lon), crop, data, municipality
    )
