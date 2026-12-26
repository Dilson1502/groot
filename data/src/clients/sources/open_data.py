"""Describe datasets of the Colombian open data portal (datos.gov.co)."""

from collections.abc import Iterable

from src.clients import http
from src.config import settings
from src.io import raw_files
from src.io.schemas import downloads

_SOCRATA = "https://www.datos.gov.co/resource/{}.json"
# Ask for more rows than any dataset has; the default is 1,000.
_MAX_ROWS = "200000"
_SUITABILITY_DATASETS = {
    settings.COFFEE: "kwvf-nwea",
    settings.COCOA: "jdjx-qer4",
}


def _query(target: str, dataset: str, **clauses: str) -> downloads.DownloadTask:
    """Build the task of a query to the portal.

    Args:
        target: Path relative to the raw folder.
        dataset: Identifier of the dataset.
        **clauses: SoQL clauses, such as `where` or `select`.

    Returns:
        The file to download.
    """
    # Fix the order: the same data must always produce the same file.
    clauses.setdefault("order", clauses.get("group", ":id"))
    params = {"$limit": _MAX_ROWS, **{f"${k}": v for k, v in clauses.items()}}
    return downloads.DownloadTask(
        target,
        _SOCRATA.format(dataset),
        http.is_json,
        tuple(params.items()),
        refreshable=True,
    )


class CoreOpenData:
    """Provide yields, municipalities, harvest calendar and suitability."""

    name = "datos.gov.co"
    essential = True
    threads = 4
    pause_s = 0.0

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List one file per dataset.

        Yields:
            The files to download.
        """
        yield _query(
            raw_files.EVA_OLD, "2pnw-mmge", where="cultivo in('CAFE','CACAO')"
        )
        yield _query(
            raw_files.EVA_NEW, "uejq-wxrr", where="cultivo in('Café','Cacao')"
        )
        yield _query(raw_files.MUNICIPALITIES, "gdxc-w37w")
        yield _query(
            raw_files.HARVEST_CALENDAR,
            "6nv9-uruw",
            where="cultivo in('Café','Cacao') and calendario='Cosechas'",
        )
        for crop, dataset in _SUITABILITY_DATASETS.items():
            # Add up on the server: the polygons are too heavy and are not used.
            yield _query(
                raw_files.SUITABILITY[crop],
                dataset,
                select="cod_dane_m,aptitud,sum(area_ha) as area_ha",
                group="cod_dane_m,aptitud",
            )


class ComplementaryOpenData:
    """Provide soil analyses and farm credit."""

    name = "soils and credit"
    essential = False
    threads = 3
    pause_s = 0.0

    def list_tasks(self) -> Iterable[downloads.DownloadTask]:
        """List one file per dataset.

        Yields:
            The files to download.
        """
        yield _query(
            raw_files.SOILS,
            "ch4u-f3i5",
            select="departamento,municipio,cultivo,ph_agua_suelo,materia_organica,"
            "fosforo_bray_ii,aluminio_intercambiable,calcio_intercambiable,"
            "magnesio_intercambiable,potasio_intercambiable,fecha_de_an_lisis",
            order="secuencial",
        )
        yield _query(
            raw_files.CREDIT,
            "jjvv-55ck",
            select="cod_municipio,cadena,date_extract_y(fecha_credito) as anio,"
            "sum(valor_credito) as valor,count(*) as n",
            where="cadena in('Café','Cacao')",
            group="cod_municipio,cadena,anio",
        )
