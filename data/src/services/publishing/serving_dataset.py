"""Gathers the processed data that the backend serves."""

from collections.abc import Iterable
import datetime
import json
import pathlib
from typing import Any

import numpy as np
import pandas as pd

from src.config import settings
from src.io import raw_files
from src.io.schemas import modeling
from src.io.schemas import serving
from src.modeling.evaluation import schemes
from src.modeling.models import neighbors
from src.services.experiments import base
from src.services.experiments import location
from src.services.experiments import model_specs
from src.services.publishing import forecast_rows
from src.transforms.climate import summaries
from src.transforms.eva import audit
from src.transforms.location import outline
from src.transforms.location import relative_yield

# Year, yield, harvested area and flag; discarded records have no values.
HistoryRow = tuple[int, float | None, int | None, str]

_MAX_DISTANCE_KM = 30
# Mean cooling with height: about 6 °C per 1,000 m.
_LAPSE_RATE_C_PER_KM = 6.0
_TREND_YEARS = 25
_MIN_YEARS_FOR_QUALITY = 5
_OPEN_DATA = "https://www.datos.gov.co/d/"
# Identifier, prefix of the downloaded files and address for the reader.
_SOURCES = (
    ("eva_old", raw_files.EVA_OLD, _OPEN_DATA + "2pnw-mmge"),
    ("eva_new", raw_files.EVA_NEW, _OPEN_DATA + "uejq-wxrr"),
    (
        "suitability_coffee",
        raw_files.SUITABILITY["coffee"],
        _OPEN_DATA + "kwvf-nwea",
    ),
    (
        "suitability_cocoa",
        raw_files.SUITABILITY["cocoa"],
        _OPEN_DATA + "jdjx-qer4",
    ),
    ("municipalities", raw_files.MUNICIPALITIES, _OPEN_DATA + "gdxc-w37w"),
    ("temperature", raw_files.POWER_DIR + "/", "https://power.larc.nasa.gov/"),
    (
        "rainfall",
        raw_files.CHIRPS_DIR + "/",
        "https://www.chc.ucsb.edu/data/chirps3",
    ),
    (
        "elevation",
        raw_files.ELEVATION_DIR + "/",
        "https://www.opentopodata.org/",
    ),
    ("outline", raw_files.OUTLINE, "https://www.naturalearthdata.com/"),
)
_ACCURACY = (
    "r2",
    "r2_ci_low",
    "r2_ci_high",
    "spearman",
    "spearman_ci_low",
    "spearman_ci_high",
    "low_tercile",
    "high_tercile",
    "pct_high_correct",
)
_CONTRIBUTION_FIELDS = (
    "r2_without",
    "r2_with",
    "delta_r2",
    "ci_low",
    "ci_high",
)


def _rounded(row: pd.Series, fields: tuple[str, ...]) -> dict[str, float]:
    """Rounds some columns of a row.

    Args:
        row: Row of a table.
        fields: Columns to keep.

    Returns:
        Values with three decimals, by column.
    """
    return {f: round(float(row[f]), 3) for f in fields}


def _location_test(table: pd.DataFrame, crop: str) -> dict[str, pd.Series]:
    """Finds the tests trained on the old series and evaluated on the new.

    Args:
        table: Location validation table.
        crop: Crop.

    Returns:
        Row of the neighbors, by held-out unit.
    """
    test = table[
        (table["crop"] == crop)
        & (table["trained_on"] == relative_yield.OLD)
        & (table["evaluated_on"] == relative_yield.NEW)
        & (table["model"] == location.NEAREST)
    ]
    return {
        "municipality": test[
            test["scheme"] == location.HELD_OUT_MUNICIPALITY
        ].iloc[0],
        "department": test[test["scheme"] == location.HELD_OUT_DEPARTMENT].iloc[
            0
        ],
    }


def supported(accuracy: pd.Series) -> dict[str, bool]:
    """Decides what can be shown, from the accuracy in unseen places.

    The app only ranks zones (low, medium, high), so the neighbors must rank
    unseen municipalities: the Spearman interval has to be above zero. R² > 0,
    which measures the exact level, is not required; `level_supported` reports
    it separately so that the app can warn about it. The change from the
    original rule is explained in DECISIONS.md.

    Args:
        accuracy: Row of the neighbors with held-out municipalities.

    Returns:
        Whether the zone and the level are supported.
    """
    return {
        "zone_supported": bool(accuracy["spearman_ci_low"] > 0),
        "level_supported": bool(accuracy["r2"] > 0),
    }


def climate_contribution(table: pd.DataFrame, crop: str) -> dict[str, float]:
    """Finds what climate adds in future years with LightGBM.

    Args:
        table: Climate contribution table.
        crop: Crop.

    Returns:
        Both R², their difference and its interval.
    """
    row = table[
        (table["crop"] == crop)
        & (table["scheme"] == schemes.FUTURE_YEARS)
        & (table["subset"] == base.ALL)
        & (table["without"] == model_specs.LGBM_HISTORY)
    ].iloc[0]
    return _rounded(row, _CONTRIBUTION_FIELDS)


def data_quality(history: list[HistoryRow]) -> str:
    """Labels a history by its copied, adjusted or discarded years.

    Args:
        history: Rows of `yearly_history`.

    Returns:
        "good", "fair", "low" or "insufficient".
    """
    if len(history) < _MIN_YEARS_FOR_QUALITY:
        return "insufficient"
    doubtful = sum(1 for row in history if row[3]) / len(history)
    return "good" if doubtful < 0.25 else "fair" if doubtful < 0.5 else "low"


def yearly_history(
    valid: pd.DataFrame, excluded: pd.DataFrame, adjusted_years: tuple[int, ...]
) -> dict[str, list[HistoryRow]]:
    """Joins valid and discarded records of each municipality.

    Args:
        valid: Valid records of a crop.
        excluded: Discarded records of the crop.
        adjusted_years: Years with a uniform adjustment.

    Returns:
        For each code, rows of (year, yield or None, area or None, flag).
    """
    changes = audit.yearly_changes(valid).set_index(["code", "year"])
    copied = set(changes.index[changes["repeats_yield"]])
    adjusted = {
        k
        for k in changes.index[changes["same_factor"]]
        if k[1] in adjusted_years
    }
    history: dict[str, list[HistoryRow]] = {}
    valid_rows: Iterable[Any] = valid.itertuples()
    for r in valid_rows:
        key = (r.code, r.year)
        flag = (
            "copied" if key in copied else "adjusted" if key in adjusted else ""
        )
        history.setdefault(r.code, []).append((
            r.year,
            round(r.yield_t_ha, 3),
            round(r.harvested_ha),
            flag,
        ))
    excluded_rows: Iterable[Any] = excluded.itertuples()
    for r in excluded_rows:
        history.setdefault(r.code, []).append((r.year, None, None, r.reason))
    return {
        code: sorted(rows, key=lambda row: row[0])
        for code, rows in history.items()
    }


def build(
    prepared: modeling.PreparedData,
    tables: dict[str, pd.DataFrame],
    raw: pathlib.Path,
) -> serving.ServingDataset:
    """Gathers the rows of every table.

    Args:
        prepared: Clean data and climate cubes.
        tables: Published result tables, by name.
        raw: Folder of the downloaded files.

    Returns:
        The rows of the whole database.
    """
    relative = relative_yield.relative_yield(prepared.context.valid)
    codes = set(prepared.context.municipalities["code"])
    records, yields, relatives = [], [], []
    for crop in settings.CROPS:
        history = _history(prepared, crop, codes)
        records += _crop_records(prepared, crop, history)
        yields += [
            serving.YearlyYield(code, crop, *row)
            for code, rows in history.items()
            for row in rows
        ]
        relatives += _relative_yields(relative, crop, set(history))
    return serving.ServingDataset(
        municipalities=_municipalities(prepared),
        monthly_rainfall=_monthly_rainfall(prepared, codes),
        crop_records=records,
        yearly_yields=yields,
        relative_yields=relatives,
        crop_validation=[_crop_validation(tables, c) for c in settings.CROPS],
        location_accuracy=[
            row
            for c in settings.CROPS
            for row in _location_accuracy(tables["location_validation"], c)
        ],
        crop_periods=[
            row
            for c in settings.CROPS
            for row in _crop_periods(prepared, relative, c)
        ],
        yield_forecasts=forecast_rows.forecasts(tables, codes),
        forecast_validation=[
            forecast_rows.validation(tables, c) for c in settings.CROPS
        ],
        forecast_years=forecast_rows.years(tables, prepared.context.last_year),
        sources=_sources(raw),
        publication=[_publication(prepared, raw)],
    )


def _municipalities(
    prepared: modeling.PreparedData,
) -> list[serving.Municipality]:
    """Builds the municipalities.

    Args:
        prepared: Prepared data.

    Returns:
        One row per municipality.
    """
    warming = summaries.temperature_trend(prepared.power)
    municipalities: Iterable[Any] = prepared.context.municipalities.sort_values(
        "code"
    ).itertuples()
    return [
        serving.Municipality(
            code=m.code,
            name=m.name,
            department=m.department,
            lat=round(m.lat, 4),
            lon=round(m.lon, 4),
            elevation_m=None if np.isnan(m.elevation) else round(m.elevation),
            warming_c_per_decade=warming.get(m.code),
        )
        for m in municipalities
    ]


def _monthly_rainfall(
    prepared: modeling.PreparedData, codes: set[str]
) -> list[serving.MonthlyRainfall]:
    """Builds the rainfall.

    Args:
        prepared: Prepared data.
        codes: Municipalities to include.

    Returns:
        Twelve rows per municipality with data.
    """
    if not prepared.chirps:
        return []
    return [
        serving.MonthlyRainfall(code, month, millimeters)
        for code, values in summaries.monthly_rainfall(prepared.chirps).items()
        if code in codes
        for month, millimeters in enumerate(values, start=1)
    ]


def _history(
    prepared: modeling.PreparedData, crop: str, codes: set[str]
) -> dict[str, list[HistoryRow]]:
    """Builds the yearly history of a crop.

    Args:
        prepared: Prepared data.
        crop: Crop.
        codes: Municipalities to include.

    Returns:
        Rows of `yearly_history`, by code.
    """
    context, excluded = prepared.context, prepared.audit["excluded_records"]
    history = yearly_history(
        context.valid[context.valid["crop"] == crop],
        excluded[excluded["crop"] == crop],
        context.adjusted_years[crop],
    )
    return {code: rows for code, rows in history.items() if code in codes}


def _crop_records(
    prepared: modeling.PreparedData,
    crop: str,
    history: dict[str, list[HistoryRow]],
) -> list[serving.CropRecord]:
    """Builds the summary of a crop in each municipality.

    Args:
        prepared: Prepared data.
        crop: Crop.
        history: Result of `_history`.

    Returns:
        One row per municipality with history or suitability.
    """
    codes = set(prepared.context.municipalities["code"])
    suitability = prepared.context.suitability[crop].round(1)
    shares = {
        str(code): {
            f"{column}_pct": float(value) for column, value in row.items()
        }
        for code, row in suitability.iterrows()
        if code in codes
    }
    missing = {f"{column}_pct": None for column in suitability.columns}
    return [
        serving.CropRecord(
            code=code,
            crop=crop,
            quality=data_quality(history.get(code, [])),
            **shares.get(code, missing),
        )
        for code in sorted(set(history) | set(shares))
    ]


def _relative_yields(
    relative: pd.DataFrame, crop: str, codes: set[str]
) -> list[serving.RelativeYield]:
    """Builds the relative yields of a crop.

    Args:
        relative: Result of `relative_yield.relative_yield`.
        crop: Crop.
        codes: Municipalities to include.

    Returns:
        One row per municipality and period.
    """
    return [
        serving.RelativeYield(code, crop, period, round(float(value), 3))
        for period in relative_yield.PERIODS
        for code, value in relative_yield.municipal_mean(
            relative, crop, period
        ).items()
        if code in codes
    ]


def _crop_validation(
    tables: dict[str, pd.DataFrame], crop: str
) -> serving.CropValidation:
    """Builds the validation of a crop.

    Args:
        tables: Delivered tables, by name.
        crop: Crop.

    Returns:
        The row of the crop.
    """
    near = _location_test(tables["location_validation"], crop)["municipality"]
    shown = supported(near)
    return serving.CropValidation(
        crop=crop,
        zone_supported=shown["zone_supported"],
        level_supported=shown["level_supported"],
        **climate_contribution(tables["climate_contribution"], crop),
    )


def _location_accuracy(
    table: pd.DataFrame, crop: str
) -> list[serving.LocationAccuracy]:
    """Builds the accuracy of the neighbors.

    Args:
        table: Location validation table.
        crop: Crop.

    Returns:
        One row per held-out unit.
    """
    return [
        serving.LocationAccuracy(
            crop=crop, held_out=held_out, **_rounded(row, _ACCURACY)
        )
        for held_out, row in _location_test(table, crop).items()
    ]


def _crop_periods(
    prepared: modeling.PreparedData, relative: pd.DataFrame, crop: str
) -> list[serving.CropPeriod]:
    """Builds the national yield and the cuts of a crop.

    Args:
        prepared: Prepared data.
        relative: Result of `relative_yield.relative_yield`.
        crop: Crop.

    Returns:
        One row per period.
    """
    national = prepared.audit["national_series"]
    series = national[national["crop"] == crop]
    output = []
    for period, (first, last) in relative_yield.PERIODS.items():
        in_period = series[series["year"].between(first, last)]
        low, high = relative_yield.tercile_cuts(
            prepared.context.municipalities,
            relative_yield.municipal_mean(relative, crop, period),
            neighbors.NEIGHBORS,
        )
        output.append(
            serving.CropPeriod(
                crop,
                period,
                round(float(in_period["national_yield"].mean()), 3),
                low,
                high,
            )
        )
    return output


def _publication(
    prepared: modeling.PreparedData, raw: pathlib.Path
) -> serving.Publication:
    """Builds the shared parameters.

    Args:
        prepared: Prepared data.
        raw: Raw data folder.

    Returns:
        The only row of its table.
    """
    context = prepared.context
    topology = json.loads((raw / raw_files.OUTLINE).read_text(encoding="utf-8"))
    return serving.Publication(
        neighbors=neighbors.NEIGHBORS,
        max_distance_km=_MAX_DISTANCE_KM,
        lapse_rate_c_per_km=_LAPSE_RATE_C_PER_KM,
        trend_years=_TREND_YEARS,
        first_climate_year=settings.FIRST_CLIMATE_YEAR,
        first_year=int(context.valid["year"].min()),
        last_year=context.last_year,
        last_year_old_series=settings.LAST_YEAR_OLD_SERIES,
        outline=json.dumps(outline.country_rings(topology)),
    )


def _sources(raw: pathlib.Path) -> list[serving.Source]:
    """Builds the sources with their last download date.

    Args:
        raw: Raw data folder.

    Returns:
        One row per source.
    """
    log = json.loads((raw / raw_files.DOWNLOAD_LOG).read_text(encoding="utf-8"))
    output: list[serving.Source] = []
    for name, prefix, url in _SOURCES:
        dates = [
            e["date"][:10]
            for target, e in log.items()
            if target.startswith(prefix)
        ]
        if dates:
            output.append(
                serving.Source(
                    len(output),
                    name,
                    url,
                    datetime.date.fromisoformat(max(dates)),
                )
            )
    return output
