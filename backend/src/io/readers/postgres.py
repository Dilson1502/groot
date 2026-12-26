"""Read the dataset that the data pipeline publishes in Postgres."""

import collections
from collections.abc import Iterator
import contextlib
import datetime
from typing import Any
from typing import LiteralString

import psycopg
from psycopg import rows
from psycopg import sql
import psycopg_pool

from src.io.schemas import dataset

_TIMEOUT_S = 5
_MIN_CONNECTIONS = 1
_MAX_CONNECTIONS = 4
_OPTIONS = "-c search_path=serving -c default_transaction_read_only=on"
_SUITABILITY = ("high", "medium", "low", "unsuitable", "excluded")
_CONTRIBUTION = ("r2_without", "r2_with", "delta_r2", "ci_low", "ci_high")
_FORECAST = (
    "year",
    "low_t_ha",
    "inner_low_t_ha",
    "yield_t_ha",
    "inner_high_t_ha",
    "high_t_ha",
)
_PARAMETERS = (
    "neighbors",
    "max_distance_km",
    "lapse_rate_c_per_km",
    "trend_years",
    "first_climate_year",
    "first_year",
    "last_year",
    "last_year_old_series",
)

_Row = dict[str, Any]
_Connection = psycopg.Connection[_Row]


class PostgresReader:
    """Read the `serving` schema, with read-only access."""

    def __init__(self, url: str) -> None:
        """Open the pool of connections.

        Args:
            url: Address of Postgres, with the credentials.
        """
        self._pool: psycopg_pool.ConnectionPool[_Connection] = (
            psycopg_pool.ConnectionPool(
                url,
                min_size=_MIN_CONNECTIONS,
                max_size=_MAX_CONNECTIONS,
                timeout=_TIMEOUT_S,
                open=True,
                check=psycopg_pool.ConnectionPool.check_connection,
                kwargs={
                    "row_factory": rows.dict_row,
                    "connect_timeout": _TIMEOUT_S,
                    "options": _OPTIONS,
                    # Never reuse plans: a migration may change the tables while
                    # the backend runs.
                    "prepare_threshold": None,
                },
            )
        )

    def read_version(self) -> datetime.datetime:
        """Read the time of the last publication.

        Returns:
            The time.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """
        with self._borrow_connection() as connection:
            return _read_publication(connection, "published_at")["published_at"]

    def read(self) -> tuple[datetime.datetime, dataset.Dataset]:
        """Read every table in one transaction.

        Returns:
            The time of the publication and the dataset.

        Raises:
            DatasetUnavailableError: If there is nothing to read.
        """
        with self._borrow_connection() as connection:
            # Read this first: while this transaction lasts, the pipeline waits
            # to publish.
            publication = _read_publication(connection, "*")
            data = dataset.Dataset(
                municipalities=_read_municipalities(connection),
                metadata=_read_metadata(connection, publication),
            )
            return publication["published_at"], data

    @contextlib.contextmanager
    def _borrow_connection(self) -> Iterator[_Connection]:
        """Borrow a connection and translate its errors.

        Yields:
            The connection.

        Raises:
            DatasetUnavailableError: If the database does not answer or has no
                tables.
        """
        try:
            with self._pool.connection() as connection:
                yield connection
        except (
            psycopg.OperationalError,
            psycopg.errors.UndefinedTable,
        ) as error:
            raise dataset.DatasetUnavailableError(str(error)) from error


def _read_publication(connection: _Connection, columns: LiteralString) -> _Row:
    """Read the only row of the publication.

    Args:
        connection: Open connection.
        columns: Columns to read.

    Returns:
        The row.

    Raises:
        DatasetUnavailableError: If it is empty.
    """
    row = connection.execute(
        sql.SQL("SELECT {} FROM publication").format(sql.SQL(columns))
    ).fetchone()
    if row is None:
        raise dataset.DatasetUnavailableError("the publication is empty")
    return row


def _pick(row: _Row, fields: tuple[str, ...]) -> _Row:
    """Keep some columns of a row.

    Args:
        row: Row of a table.
        fields: Columns to keep.

    Returns:
        The values, by column.
    """
    return {f: row[f] for f in fields}


def _read_municipalities(
    connection: _Connection,
) -> tuple[dataset.Municipality, ...]:
    """Read the municipalities with everything they contain.

    Args:
        connection: Open connection.

    Returns:
        The municipalities, sorted by code.
    """
    rainfall: dict[str, list[int]] = collections.defaultdict(list)
    for r in connection.execute(
        "SELECT * FROM monthly_rainfall ORDER BY code, month"
    ):
        rainfall[r["code"]].append(r["rainfall_mm"])
    crops = _read_crop_records(connection)
    forecasts: dict[str, dict[str, tuple[dataset.YieldForecast, ...]]] = (
        collections.defaultdict(dict)
    )
    for r in connection.execute("SELECT * FROM yield_forecasts ORDER BY year"):
        own = forecasts[r["code"]]
        year = dataset.YieldForecast(**_pick(r, _FORECAST))
        own[r["crop"]] = (*own.get(r["crop"], ()), year)
    return tuple(
        dataset.Municipality(
            code=m["code"],
            name=m["name"],
            department=m["department"],
            location=dataset.Point(m["lat"], m["lon"]),
            elevation_m=m["elevation_m"],
            monthly_rainfall_mm=tuple(rainfall[m["code"]])
            if m["code"] in rainfall
            else None,
            warming_c_per_decade=m["warming_c_per_decade"],
            crops=crops[m["code"]],
            forecasts=forecasts[m["code"]],
        )
        for m in connection.execute(
            "SELECT * FROM municipalities ORDER BY code"
        )
    )


def _read_crop_records(
    connection: _Connection,
) -> dict[str, dict[str, dataset.CropRecord]]:
    """Read the crops of each municipality.

    Args:
        connection: Open connection.

    Returns:
        Crops, by municipality code and crop.
    """
    history: dict[tuple[str, str], list[dataset.YearRecord]] = (
        collections.defaultdict(list)
    )
    relative: dict[tuple[str, str], dict[str, float]] = collections.defaultdict(
        dict
    )
    for r in connection.execute(
        "SELECT * FROM yearly_yields ORDER BY code, crop, year"
    ):
        history[r["code"], r["crop"]].append(
            dataset.YearRecord(
                r["year"], r["yield_t_ha"], r["harvested_ha"], r["flag"]
            )
        )
    for r in connection.execute("SELECT * FROM relative_yields"):
        relative[r["code"], r["crop"]][r["period"]] = r["value"]
    crops: dict[str, dict[str, dataset.CropRecord]] = collections.defaultdict(
        dict
    )
    for r in connection.execute("SELECT * FROM crop_records"):
        key = r["code"], r["crop"]
        shares = {name: r[f"suitability_{name}_pct"] for name in _SUITABILITY}
        crops[r["code"]][r["crop"]] = dataset.CropRecord(
            history=tuple(history[key]),
            quality=r["quality"],
            relative_yield=relative[key],
            suitability_pct=None if None in shares.values() else shares,
        )
    return crops


def _read_comparisons(
    connection: _Connection,
) -> dict[tuple[str, int], dataset.ComparisonTest]:
    """Read the tests of the comparison of municipalities.

    Args:
        connection: Open connection.

    Returns:
        The tests, by crop and predicted year. There are none between the
        migration that adds them and the next load.
    """
    odds = collections.defaultdict(list)
    for r in connection.execute(
        "SELECT * FROM comparison_odds ORDER BY min_gap_pct"
    ):
        key = r.pop("crop"), r.pop("year")
        odds[key].append(dataset.ComparisonOdds(**r))
    return {
        (key := (r.pop("crop"), r.pop("year"))): dataset.ComparisonTest(
            odds=tuple(odds[key]), **r
        )
        for r in connection.execute("SELECT * FROM comparison_tests")
    }


def _read_metadata(
    connection: _Connection, publication: _Row
) -> dataset.Metadata:
    """Read the parameters and the validation results.

    Args:
        connection: Open connection.
        publication: Row with the parameters.

    Returns:
        The metadata.
    """
    accuracy: dict[str, dict[str, _Row]] = collections.defaultdict(dict)
    periods: dict[str, dict[str, _Row]] = collections.defaultdict(dict)
    for r in connection.execute("SELECT * FROM location_accuracy"):
        accuracy[r.pop("crop")][r.pop("held_out")] = r
    for r in connection.execute("SELECT * FROM crop_periods"):
        periods[r["crop"]][r["period"]] = r
    comparisons = _read_comparisons(connection)
    tested = collections.defaultdict(list)
    for r in connection.execute("SELECT * FROM forecast_years ORDER BY year"):
        crop = r.pop("crop")
        comparison = comparisons.get((crop, r["year"]))
        tested[crop].append(dataset.ForecastYear(comparison=comparison, **r))
    # Expect no rows between the migration that adds it and the next load.
    forecasts = {
        (crop := r.pop("crop")): dataset.ForecastValidation(
            years=tuple(tested[crop]), **r
        )
        for r in connection.execute("SELECT * FROM forecast_validation")
    }
    crops = {}
    # Put coffee first, as in `dataset.Crop`.
    for r in connection.execute(
        "SELECT * FROM crop_validation ORDER BY crop DESC"
    ):
        crop = r["crop"]
        crops[crop] = dataset.CropValidation(
            zone_supported=r["zone_supported"],
            level_supported=r["level_supported"],
            held_out_municipality=accuracy[crop]["municipality"],
            held_out_department=accuracy[crop]["department"],
            climate_contribution=_pick(r, _CONTRIBUTION),
            national_yield={
                p: v["national_yield_t_ha"] for p, v in periods[crop].items()
            },
            tercile_cuts={
                p: (v["low_cut"], v["high_cut"])
                for p, v in periods[crop].items()
            },
            forecast=forecasts.get(crop),
        )
    sources = tuple(
        dataset.SourceInfo(s["id"], s["url"], s["downloaded_on"].isoformat())
        for s in connection.execute("SELECT * FROM sources ORDER BY position")
    )
    outline = tuple(tuple(map(tuple, ring)) for ring in publication["outline"])
    return dataset.Metadata(
        crops=crops,
        sources=sources,
        outline=outline,
        **_pick(publication, _PARAMETERS),
    )
