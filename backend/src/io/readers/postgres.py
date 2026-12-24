"""Reads the dataset that the data pipeline publishes in Postgres."""

import collections
import contextlib
import datetime
from collections.abc import Iterator

import psycopg
import psycopg_pool
from psycopg import rows

from src.io.schemas import dataset

_TIMEOUT_S = 5
_SUITABILITY = ("high", "medium", "low", "unsuitable", "excluded")
_CONTRIBUTION = ("r2_without", "r2_with", "delta_r2", "ci_low", "ci_high")
_PARAMETERS = (
    "neighbors", "max_distance_km", "lapse_rate_c_per_km", "trend_years",
    "first_climate_year", "first_year", "last_year", "last_year_old_series")

_Row = dict[str, object]


class PostgresReader:
    """Source of data over the `serving` schema. Its connections cannot write."""

    def __init__(self, url: str):
        self._pool = psycopg_pool.ConnectionPool(
            url, min_size=1, max_size=4, timeout=_TIMEOUT_S, open=True,
            check=psycopg_pool.ConnectionPool.check_connection,
            kwargs={
                "row_factory": rows.dict_row, "connect_timeout": _TIMEOUT_S,
                "options": "-c search_path=serving -c default_transaction_read_only=on",
                # The pipeline drops and creates the tables: plans must not be reused.
                "prepare_threshold": None})

    def version(self) -> datetime.datetime:
        """Time of the last publication."""
        with self._connection() as connection:
            return _publication(connection, "published_at")["published_at"]

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """Reads every table in one transaction."""
        with self._connection() as connection:
            # Always first: while this transaction lasts, the pipeline waits to publish.
            publication = _publication(connection, "*")
            data = dataset.Dataset(
                municipalities=_municipalities(connection),
                metadata=_metadata(connection, publication))
            return publication["published_at"], data

    @contextlib.contextmanager
    def _connection(self) -> Iterator[psycopg.Connection]:
        try:
            with self._pool.connection() as connection:
                yield connection
        except (psycopg.OperationalError, psycopg.errors.UndefinedTable) as error:
            raise dataset.DatasetUnavailableError(str(error)) from error


def _publication(connection: psycopg.Connection, columns: str) -> _Row:
    row = connection.execute(f"SELECT {columns} FROM publication").fetchone()
    if row is None:
        raise dataset.DatasetUnavailableError("the publication is empty")
    return row


def _pick(row: _Row, fields: tuple[str, ...]) -> _Row:
    return {f: row[f] for f in fields}


def _municipalities(connection: psycopg.Connection) -> tuple[dataset.Municipality, ...]:
    rainfall = collections.defaultdict(list)
    for r in connection.execute("SELECT * FROM monthly_rainfall ORDER BY code, month"):
        rainfall[r["code"]].append(r["rainfall_mm"])
    crops = _crop_records(connection)
    return tuple(
        dataset.Municipality(
            code=m["code"], name=m["name"], department=m["department"],
            location=dataset.Point(m["lat"], m["lon"]), elevation_m=m["elevation_m"],
            monthly_rainfall_mm=tuple(rainfall[m["code"]]) if m["code"] in rainfall else None,
            warming_c_per_decade=m["warming_c_per_decade"], crops=crops[m["code"]])
        for m in connection.execute("SELECT * FROM municipalities ORDER BY code"))


def _crop_records(
    connection: psycopg.Connection
) -> dict[str, dict[str, dataset.CropRecord]]:
    """Crops of each municipality."""
    history, relative = collections.defaultdict(list), collections.defaultdict(dict)
    for r in connection.execute("SELECT * FROM yearly_yields ORDER BY code, crop, year"):
        history[r["code"], r["crop"]].append(
            dataset.YearRecord(r["year"], r["yield_t_ha"], r["harvested_ha"], r["flag"]))
    for r in connection.execute("SELECT * FROM relative_yields"):
        relative[r["code"], r["crop"]][r["period"]] = r["value"]
    crops = collections.defaultdict(dict)
    for r in connection.execute("SELECT * FROM crop_records"):
        key = r["code"], r["crop"]
        shares = {name: r[f"suitability_{name}_pct"] for name in _SUITABILITY}
        crops[r["code"]][r["crop"]] = dataset.CropRecord(
            history=tuple(history[key]), quality=r["quality"], relative_yield=relative[key],
            suitability_pct=None if None in shares.values() else shares)
    return crops


def _metadata(connection: psycopg.Connection, publication: _Row) -> dataset.Metadata:
    accuracy, periods = collections.defaultdict(dict), collections.defaultdict(dict)
    for r in connection.execute("SELECT * FROM location_accuracy"):
        accuracy[r.pop("crop")][r.pop("held_out")] = r
    for r in connection.execute("SELECT * FROM crop_periods"):
        periods[r["crop"]][r["period"]] = r
    crops = {}
    # Coffee goes first, as in `dataset.Crop`.
    for r in connection.execute("SELECT * FROM crop_validation ORDER BY crop DESC"):
        crop = r["crop"]
        crops[crop] = dataset.CropValidation(
            zone_supported=r["zone_supported"], level_supported=r["level_supported"],
            held_out_municipality=accuracy[crop]["municipality"],
            held_out_department=accuracy[crop]["department"],
            climate_contribution=_pick(r, _CONTRIBUTION),
            national_yield={
                p: v["national_yield_t_ha"] for p, v in periods[crop].items()},
            tercile_cuts={
                p: (v["low_cut"], v["high_cut"]) for p, v in periods[crop].items()})
    sources = tuple(
        dataset.SourceInfo(s["id"], s["url"], s["downloaded_on"].isoformat())
        for s in connection.execute("SELECT * FROM sources ORDER BY position"))
    outline = tuple(tuple(map(tuple, ring)) for ring in publication["outline"])
    return dataset.Metadata(
        crops=crops, sources=sources, outline=outline, **_pick(publication, _PARAMETERS))
