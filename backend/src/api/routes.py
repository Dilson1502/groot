"""HTTP routes. They only translate between HTTP and the services."""

from typing import Annotated

import fastapi

from src.io.schemas import dataset
from src.io.schemas import responses
from src.services import catalog
from src.services import dataset_store
from src.services import site_assessment

router = fastapi.APIRouter(prefix="/api/v1")

# Without limits on purpose: the validation explains what is wrong with each site.
_Degrees = Annotated[float, fastapi.Query(allow_inf_nan=False)]


def _current_dataset(request: fastapi.Request) -> dataset.Dataset:
    store: dataset_store.DatasetStore = request.app.state.store
    return store.get()


_Data = Annotated[dataset.Dataset, fastapi.Depends(_current_dataset)]


@router.get("/health")
def health(data: _Data) -> responses.Health:
    """Answers only when the dataset can be read."""
    del data
    return responses.Health("ok")


@router.get("/metadata")
def metadata(data: _Data) -> dataset.Metadata:
    """Periods, validation results, sources and country outline."""
    return data.metadata


@router.get("/municipalities")
def municipalities(data: _Data) -> list[responses.MunicipalitySummary]:
    """Municipalities with coordinates and crops."""
    return catalog.list_municipalities(data)


@router.get("/assessment")
def assessment(
    data: _Data, lat: _Degrees, lon: _Degrees, crop: dataset.Crop
) -> responses.SiteAssessment | responses.InvalidSite:
    """What happened around a site for a crop, or why the site cannot be assessed."""
    return site_assessment.assess(dataset.Point(lat, lon), crop, data)
