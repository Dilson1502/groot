"""Check the generated files. Skip it when the analysis has not been run.

The names are written out here on purpose: they are the delivery contract, and
these tests must fail if the code changes any of them.
"""

import os

import numpy as np
import pandas as pd
import psycopg
from psycopg import rows
import pytest

from src.config import settings
from src.io import raw_files
from src.io.readers import result_tables
from src.io.schemas import result_files
from src.modeling.evaluation import schemes
from src.services.publishing.report import training
from src.services.publishing.report import writer

_PATHS = settings.find_paths()
_CONTRIBUTION = {"r2_without", "r2_with", "delta_r2", "ci_low", "ci_high"}
_COLUMNS = {
    "metrics.csv": {"scheme", "crop", "model", "n", "r2", "rmse", "mae"},
    "excluded_records.csv": {"crop", "code", "year", "reason"},
    "audit_by_year.csv": {
        "crop",
        "year",
        "pct_repeats_yield",
        "pct_same_factor",
        "previous_year_correlation",
    },
    "outliers.csv": {"crop", "code", "year", "yield_t_ha", "ratio"},
    "national_series.csv": {
        "crop",
        "year",
        "production_t",
        "harvested_ha",
        "national_yield",
        "million_bags",
    },
    "eva_vs_federation.csv": {
        "year",
        "eva_t",
        "federation_t",
        "eva_federation_ratio",
    },
    "climate_contribution.csv": {
        "crop",
        "scheme",
        "subset",
        "without",
        "with_block",
    }
    | _CONTRIBUTION,
    "placebo.csv": {"crop", "seed", "r2"},
    "forecasts.csv": {
        "crop",
        "code",
        "year",
        "q10",
        "q25",
        "q50",
        "q75",
        "q90",
    },
    "forecast_comparison.csv": {
        "crop",
        "method",
        "subset",
        "pinball_loss",
        "coverage_pct",
    },
    "forecast_validation.csv": {
        "crop",
        "subset",
        "n",
        "coverage_pct",
        "below_pct",
        "above_pct",
        "inner_coverage_pct",
        "mean_width",
        "mae_without",
        "mae_with",
    }
    | _CONTRIBUTION,
    "forecast_by_year.csv": {"crop", "year", "n", "coverage_pct"},
    "horizon_validation.csv": {
        "crop",
        "years_ahead",
        "tested_years",
        "coverage_pct",
        "worst_coverage_pct",
        "pinball_loss",
        "pinball_last_yield",
        "pinball_national",
        "meets_rule",
        "shown",
    },
    "horizon_by_year.csv": {"crop", "years_ahead", "year", "coverage_pct"},
    "comparison_validation.csv": {
        "crop",
        "years_ahead",
        "figures",
        "tested_years",
        "n_pairs",
        "score",
        "score_ci_low",
        "score_ci_high",
        "last_yield_score",
        "change",
        "floor",
        "ceiling",
        "favorite_supported",
        "floor_supported",
        "ceiling_supported",
    },
    "comparison_odds.csv": {
        "crop",
        "years_ahead",
        "figures",
        "min_gap_pct",
        "n_pairs",
        "win_pct",
        "tie_pct",
        "score",
        "verdict",
    },
    "federation_contribution.csv": {"subset", "model", "block"} | _CONTRIBUTION,
    "location_validation.csv": {
        "crop",
        "trained_on",
        "evaluated_on",
        "scheme",
        "model",
        "r2",
        "spearman",
        "low_tercile",
        "high_tercile",
    },
}
_FUTURE_MODELS = {
    "baseline: previous year",
    "baseline: historical mean",
    "ridge: history",
    "ridge: history+climate",
    "lgbm: history",
    "lgbm: history+climate+ENSO",
    "lgbm: climate only",
    "FE panel + climate",
}

pytestmark = pytest.mark.skipif(
    not (_PATHS.results / "metrics.csv").exists(),
    reason="the analysis has not been run",
)


def _read(name: str) -> pd.DataFrame:
    """Read a delivered table.

    Args:
        name: Name of the file.

    Returns:
        The table, with the codes as text.
    """
    return pd.read_csv(_PATHS.results / name, dtype={"code": str})


def test_the_folder_has_exactly_the_delivered_files() -> None:
    files = {path.name for path in _PATHS.results.iterdir()}
    assert files == set(result_files.FILES.values())


@pytest.mark.parametrize("name", sorted(_COLUMNS))
def test_mandatory_columns(name: str) -> None:
    table = _read(name)
    assert _COLUMNS[name] <= set(table.columns)
    assert len(table)
    if "crop" in table:
        assert set(table["crop"]) == {"coffee", "cocoa"}
    if "code" in table:
        assert table["code"].str.fullmatch(r"\d{5}").all()


def test_predictions_are_complete_and_on_the_same_rows() -> None:
    table = pd.read_parquet(_PATHS.results / "predictions.parquet")
    assert list(table.columns) == [
        "crop",
        "code",
        "year",
        "yield_t_ha",
        "lag1",
        "scheme",
        "model",
        "prediction",
    ]
    future = table.loc[table["scheme"] == "future years", "model"]
    assert set(future) == _FUTURE_MODELS
    keys = ["crop", "scheme", "model", "code", "year"]
    assert not table.duplicated(keys).any()
    row_keys = pd.util.hash_pandas_object(table[["code", "year"]], index=False)
    digests = row_keys.groupby([
        table["crop"],
        table["scheme"],
        table["model"],
    ]).sum()
    assert (digests.groupby(level=[0, 1]).nunique() == 1).all()


def test_metrics_come_from_the_predictions() -> None:
    table = pd.read_parquet(_PATHS.results / "predictions.parquet")
    keys = ["scheme", "crop", "model"]
    r2 = _read("metrics.csv").set_index(keys)["r2"].to_dict()
    for key, g in table.groupby(keys):
        residual = ((g["yield_t_ha"] - g["prediction"]) ** 2).sum()
        total = ((g["yield_t_ha"] - g["yield_t_ha"].mean()) ** 2).sum()
        assert r2[key] == pytest.approx(1 - residual / total, abs=1e-4)


def test_mandatory_rows_and_repetitions() -> None:
    seeds = _read("placebo.csv").groupby("crop")["seed"].count()
    assert (seeds >= 20).all()
    federation = _read("federation_contribution.csv")
    last_year = _read("national_series.csv")["year"].max()
    assert f"all 2014-{last_year}" in set(federation["subset"])
    assert set(federation["model"]) == {"rule", "ridge", "lgbm"}
    assert "+ full-year Federation production" in set(federation["block"])
    location_models = set(_read("location_validation.csv")["model"])
    assert "neighbors (10 nearest)" in location_models


def test_forecasts_are_for_the_years_that_are_shown() -> None:
    forecasts = _read("forecasts.csv")
    last_year = _read("national_series.csv")["year"].max()
    test = _read("horizon_validation.csv")
    shown = test[test["shown"]]
    expected = set(zip(shown["crop"], shown["years_ahead"], strict=True))
    ahead = forecasts["year"] - last_year
    assert set(zip(forecasts["crop"], ahead, strict=True)) == expected
    assert not forecasts.duplicated(["crop", "code", "year"]).any()
    limits = forecasts[["q10", "q25", "q50", "q75", "q90"]]
    assert (limits["q10"] >= 0).all()
    assert (limits.diff(axis=1).iloc[:, 1:] >= 0).all(axis=None)


def test_the_first_year_ahead_repeats_the_test_of_the_method() -> None:
    chosen = _read("forecast_validation.csv")
    chosen = chosen[chosen["subset"] == "all"].set_index("crop")
    ahead = _read("horizon_validation.csv")
    first = ahead[ahead["years_ahead"] == 1].set_index("crop")
    columns = ["n", "coverage_pct", "mean_width"]
    pd.testing.assert_frame_equal(first[columns], chosen[columns], rtol=1e-3)


def test_the_groups_of_pairs_add_up_to_the_whole_comparison() -> None:
    keys = ["crop", "years_ahead", "figures"]
    whole = _read("comparison_validation.csv").set_index(keys)
    groups = _read("comparison_odds.csv")
    groups["points"] = groups["score"].fillna(0) * groups["n_pairs"]
    added = groups.groupby(keys)[["n_pairs", "points"]].sum()
    assert (added["n_pairs"] == whole["n_pairs"].reindex(added.index)).all()
    score = (added["points"] / added["n_pairs"]).reindex(whole.index)
    np.testing.assert_allclose(score, whole["score"], rtol=1e-3)


def test_a_favorite_needs_both_counts_and_a_proven_order() -> None:
    table = _read("comparison_validation.csv")
    keys = ["crop", "years_ahead"]
    for _, both in table.groupby(keys):
        own = both[both["figures"] == "own figures"].iloc[0]
        expected = (both["score_ci_low"] > 50).all() and (
            own["change_ci_high"] >= 0
        )
        assert (both["favorite_supported"] == expected).all()


def test_the_forecast_uses_the_method_with_the_lowest_loss() -> None:
    table = _read("forecast_comparison.csv")
    loss = table[table["subset"] == "all"].pivot(
        index="method", columns="crop", values="pinball_loss"
    )
    relative = (loss / loss.loc["ridge + past errors"]).sum(axis=1)
    assert relative.idxmin() == "lgbm quantiles + past errors"


# Need the raw data too, which Git does not track: the report names the
# downloads that failed.
@pytest.mark.skipif(
    not all(
        (_PATHS.raw / name).exists()
        for name in (raw_files.UNAVAILABLE_SOURCES, raw_files.STALE_FILES)
    ),
    reason="the sources have not been downloaded",
)
def test_the_documents_match_the_tables() -> None:
    texts = [p.read_text(encoding="utf-8") for p in writer.list_outputs(_PATHS)]
    tables = result_tables.read_all(_PATHS.results)
    assert texts == list(writer.render(_PATHS, tables))


def test_the_research_document_counts_every_record() -> None:
    path = _PATHS.research
    text = path.read_text(encoding="utf-8")
    assert "nan" not in text.split()
    excluded = len(_read("excluded_records.csv"))
    total = excluded + _read("national_series.csv")["municipalities"].sum()
    assert f"{total:,} records were read and {excluded:,} were" in text


def test_the_report_has_the_figures_of_the_tables() -> None:
    text = _PATHS.report.read_text(encoding="utf-8")
    assert "nan" not in text.split()
    # Compute a figure separately, so as not to depend only on the generator.
    ratio = _read("eva_vs_federation.csv").set_index("year")[
        "eva_federation_ratio"
    ]
    before, since = ratio[ratio.index <= 2012], ratio[ratio.index >= 2013]
    assert f"between {before.min():.2f} and {before.max():.2f} times" in text
    assert f"between {since.min():.2f} and {since.max():.2f} since 2013" in text


@pytest.mark.skipif(
    "DATABASE_URL" not in os.environ, reason="there is no database"
)
def test_the_database_matches_the_tables() -> None:
    location = _read("location_validation.csv")
    climate = _read("climate_contribution.csv")
    forecasts = _read("horizon_validation.csv")
    with psycopg.connect(
        os.environ["DATABASE_URL"], row_factory=rows.dict_row
    ) as connection:
        accuracy = connection.execute(
            "SELECT * FROM serving.crop_validation "
            "JOIN serving.location_accuracy USING (crop) "
            "WHERE held_out = 'municipality'"
        )
        served = {row["crop"]: row for row in accuracy}
        validation = connection.execute(
            "SELECT * FROM serving.forecast_years ORDER BY crop, year"
        ).fetchall()
        excluded = connection.execute(
            "SELECT count(*) AS n FROM serving.yearly_yields "
            "WHERE yield_t_ha IS NULL"
        ).fetchall()
    assert excluded == [{"n": len(_read("excluded_records.csv"))}]
    for crop in ("coffee", "cocoa"):
        data = served[crop]
        row = location[
            (location["crop"] == crop)
            & (location["trained_on"] == "old")
            & (location["evaluated_on"] == "new")
            & (location["scheme"] == "held-out municipality")
            & (location["model"] == "neighbors (10 nearest)")
        ].iloc[0]
        for field in ("r2", "spearman", "low_tercile", "high_tercile"):
            assert data[field] == pytest.approx(row[field], abs=6e-4)
        assert data["zone_supported"] == (row["spearman_ci_low"] > 0)
        future = climate[
            (climate["crop"] == crop)
            & (climate["scheme"] == "future years")
            & (climate["subset"] == "all")
            & (climate["without"] == "lgbm: history")
        ].iloc[0]
        assert data["delta_r2"] == pytest.approx(future["delta_r2"], abs=6e-4)
        shown = forecasts[(forecasts["crop"] == crop) & forecasts["shown"]]
        coverage = [r["coverage_pct"] for r in validation if r["crop"] == crop]
        assert coverage == pytest.approx(
            shown["coverage_pct"].tolist(), abs=0.06
        )


def test_the_research_document_uses_every_row_of_the_models() -> None:
    samples = training.read_samples(_PATHS.results)
    tested = pd.read_csv(_PATHS.results / "metrics.csv")
    tested = tested[tested["scheme"] == schemes.RANDOM_SPLIT]
    counts = tested.groupby("crop")["n"].first()
    assert not samples.duplicated().any()
    assert samples.groupby("crop").size().to_dict() == counts.to_dict()
