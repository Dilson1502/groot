"""Test that the history does not use the predicted year."""

import pandas as pd
import pytest

from src.transforms.features import history


def _build_records() -> pd.DataFrame:
    """Build the records of two municipalities, one of them without 2013.

    Returns:
        The records.
    """
    return pd.DataFrame({
        "code": ["05001"] * 4 + ["05002"] * 2,
        "year": [2010, 2011, 2012, 2014, 2010, 2011],
        "yield_t_ha": [1.0, 2.0, 3.0, 9.0, 0.5, 0.7],
        "harvested_ha": 100.0,
        "planted_ha": 120.0,
    })


def test_lags_follow_calendar_years() -> None:
    table = history.build_history(_build_records())
    assert table.loc[2, "lag1"] == 2.0
    assert table.loc[2, "lag2"] == 1.0
    # Find no 2013, without jumping to 2012.
    assert pd.isna(table.loc[3, "lag1"])
    assert table.loc[3, "lag2"] == 3.0
    assert table.loc[3, "past_mean"] == pytest.approx(2.0)
    assert pd.isna(table.loc[4, "past_mean"])  # Never mix municipalities.


def test_the_future_does_not_change_the_history() -> None:
    records = _build_records()
    before = history.build_history(records)
    columns = ["yield_t_ha", "harvested_ha", "planted_ha"]
    records.loc[records["year"] >= 2012, columns] *= 7
    after = history.build_history(records)
    up_to_2012 = records["year"] <= 2012
    pd.testing.assert_frame_equal(before[up_to_2012], after[up_to_2012])


def test_years_ahead_only_use_what_was_known_before() -> None:
    records = _build_records()
    rows = history.build_ahead(records, 2)
    # Keep only the two with a yield two years before; 2016 has no record.
    keys = list(zip(rows["code"], rows["year"], strict=True))
    assert keys == [("05001", 2012), ("05001", 2014), ("05001", 2016)]
    # Use what was known in 2010, 2012 and 2014.
    assert rows["lag1"].tolist() == [1.0, 3.0, 9.0]
    assert rows["yield_t_ha"].tolist()[:2] == [3.0, 9.0]
    assert pd.isna(rows["yield_t_ha"].iloc[2])


def test_the_next_year_has_the_features_of_a_tested_year() -> None:
    """Show the forecast what the tested predictions saw."""
    records = _build_records()
    past = records[records["year"] < 2012]
    upcoming = history.build_next_year(past, 2012)
    assert upcoming["code"].tolist() == ["05001", "05002"]
    tested = history.build_history(records)[records["year"] == 2012]
    pd.testing.assert_frame_equal(
        upcoming.loc[upcoming["code"] == "05001", tested.columns],
        tested.reset_index(drop=True),
        check_dtype=False,
    )
