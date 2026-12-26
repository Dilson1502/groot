"""Test the validation schemes, the metrics and the models."""

import numpy as np
import pandas as pd
import pytest

from src.config import settings
from src.modeling.evaluation import metrics
from src.modeling.evaluation import schemes
from src.modeling.models import learners
from src.modeling.models import panel
from src.transforms.location import distance


@pytest.fixture(name="rows")
def _rows() -> pd.DataFrame:
    """Build the rows of 24 municipalities of three departments.

    Returns:
        Code and year of each row.
    """
    codes = [f"{d:02d}{m:03d}" for d in (5, 17, 25) for m in range(8)]
    return pd.DataFrame(
        [(c, y) for c in codes for y in range(2008, 2026)],
        columns=["code", "year"],
    )


def test_future_years_train_only_with_the_past(rows: pd.DataFrame) -> None:
    for train, test in schemes.FutureYears().generate_splits(rows):
        assert rows["year"].iloc[train].max() < rows["year"].iloc[test].min()


def test_future_years_include_a_new_year_without_code_changes() -> None:
    rows = pd.DataFrame({"code": "05001", "year": range(2007, 2028)})
    tested = [
        int(rows["year"].iloc[t[0]])
        for _, t in schemes.FutureYears().generate_splits(rows)
    ]
    assert tested == list(range(2013, 2028))


@pytest.mark.parametrize("digits, parts", [(5, 5), (2, None)])
def test_new_groups_share_nothing_and_cover_everything(
    rows: pd.DataFrame, digits: int, parts: int | None
) -> None:
    seen: list[int] = []
    for train, test in schemes.NewGroups(digits, parts).generate_splits(rows):
        group = rows["code"].str[:digits]
        assert not set(group.iloc[train]) & set(group.iloc[test])
        seen += list(test)
    assert sorted(seen) == list(range(len(rows)))


def test_contribution_is_zero_when_predictions_are_equal(
    rows: pd.DataFrame,
) -> None:
    actual = np.random.default_rng(1).normal(size=len(rows))
    change = metrics.measure_contribution(
        actual,
        actual * 0.5,
        actual * 0.5,
        rows["year"].to_numpy(),
        rows["code"].to_numpy(),
        50,
    )
    assert change.delta == change.ci_low == change.ci_high == 0


def test_contribution_equals_weighting_row_by_row(rows: pd.DataFrame) -> None:
    """Check that the shortcut by cells matches repeating the rows."""
    actual, without, with_block = np.random.default_rng(5).normal(
        size=(3, len(rows))
    )
    change = metrics.measure_contribution(
        actual,
        without,
        with_block,
        rows["year"].to_numpy(),
        rows["code"].to_numpy(),
        1,
    )
    year_pos, code_pos = (
        pd.factorize(rows["year"])[0],
        pd.factorize(rows["code"])[0],
    )
    rng = np.random.default_rng(settings.SEED)
    draws = [
        rng.multinomial(n, np.full(n, 1 / n), size=1)[0]
        for n in (year_pos.max() + 1, code_pos.max() + 1)
    ]
    repeated = np.repeat(
        np.arange(len(rows)), draws[0][year_pos] * draws[1][code_pos]
    )
    expected = metrics.compute_r2(
        actual[repeated], with_block[repeated]
    ) - metrics.compute_r2(actual[repeated], without[repeated])
    assert change.ci_low == pytest.approx(expected)


def test_contribution_detects_a_real_improvement(rows: pd.DataFrame) -> None:
    rng = np.random.default_rng(1)
    actual = rng.normal(size=len(rows))
    change = metrics.measure_contribution(
        actual,
        np.zeros(len(actual)),
        actual + rng.normal(0, 0.3, len(actual)),
        rows["year"].to_numpy(),
        rows["code"].to_numpy(),
        200,
    )
    assert change.ci_low > 0.5


def test_ranking_summary_tells_order_from_level() -> None:
    actual = np.linspace(0.5, 1.5, 90)
    department = np.repeat([f"{i:02d}" for i in range(9)], 10)
    # Shift the level but keep the order: Spearman 1 and negative R².
    summary = metrics.summarize_ranking(actual, actual + 2, department)
    assert summary["spearman"] == pytest.approx(1)
    assert summary["r2"] < 0
    assert summary["pct_high_correct"] == 100
    assert summary["high_tercile"] > summary["low_tercile"]
    assert "spearman" not in metrics.summarize_ranking(
        actual, actual, department, ranks=False
    )


def test_panel_recovers_the_slope_and_predicts_new_municipalities(
    rows: pd.DataFrame,
) -> None:
    x = rows[["code"]].assign(
        rain=np.random.default_rng(2).normal(size=len(rows))
    )
    effect = rows["code"].map({
        c: i for i, c in enumerate(rows["code"].unique())
    })
    y = (effect + 0.7 * x["rain"]).to_numpy()
    model = panel.FixedEffectsPanel()
    model.fit(x, y)
    np.testing.assert_allclose(model.predict(x), y, atol=1e-8)
    new = model.predict(pd.DataFrame({"code": ["99999"], "rain": [0.0]}))
    assert new[0] == pytest.approx(effect.mean())


def test_year_effect_absorbs_a_purely_national_signal(
    rows: pd.DataFrame,
) -> None:
    rng = np.random.default_rng(3)
    national = (
        rows["year"]
        .map(dict(zip(range(2008, 2026), rng.normal(size=18), strict=True)))
        .to_numpy()
    )
    y = national + rng.normal(0, 0.1, len(rows))
    x = national[:, None]
    with_year = panel.compute_within_r2(
        y,
        x + rng.normal(0, 1e-3, x.shape),
        [rows["code"].to_numpy(), rows["year"].to_numpy()],
    )
    assert panel.compute_within_r2(y, x, [rows["code"].to_numpy()]) > 0.9
    assert with_year < 0.05


def test_lgbm_is_deterministic() -> None:
    rng = np.random.default_rng(4)
    x = pd.DataFrame(rng.normal(size=(400, 4)))
    y = x[0].to_numpy() + rng.normal(size=400)
    predictions = []
    for _ in range(2):
        model = learners.Lgbm()
        model.fit(x, y)
        predictions.append(model.predict(x))
    np.testing.assert_array_equal(predictions[0], predictions[1])


def test_distance_between_bogota_and_medellin() -> None:
    km = distance.compute_distances_km([4.61], [-74.08], [6.25], [-75.56])[0, 0]
    assert km == pytest.approx(245, abs=5)
