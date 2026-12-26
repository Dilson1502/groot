"""The history cannot use information from the predicted year."""

import pandas as pd
import pytest

from src.transforms.features import history


def _records() -> pd.DataFrame:
    return pd.DataFrame({
        "code": ["05001"] * 4 + ["05002"] * 2,
        "year": [2010, 2011, 2012, 2014, 2010, 2011],
        "yield_t_ha": [1.0, 2.0, 3.0, 9.0, 0.5, 0.7],
        "harvested_ha": 100.0,
        "planted_ha": 120.0,
    })


def test_lags_follow_calendar_years() -> None:
    table = history.history(_records())
    assert table.loc[2, "lag1"] == 2.0
    assert table.loc[2, "lag2"] == 1.0
    # There is no 2013: it does not jump to 2012.
    assert pd.isna(table.loc[3, "lag1"])
    assert table.loc[3, "lag2"] == 3.0
    assert table.loc[3, "past_mean"] == pytest.approx(2.0)
    assert pd.isna(table.loc[4, "past_mean"])  # Municipalities are not mixed.


def test_the_future_does_not_change_the_history() -> None:
    records = _records()
    before = history.history(records)
    columns = ["yield_t_ha", "harvested_ha", "planted_ha"]
    records.loc[records["year"] >= 2012, columns] *= 7
    after = history.history(records)
    up_to_2012 = records["year"] <= 2012
    pd.testing.assert_frame_equal(before[up_to_2012], after[up_to_2012])


def test_years_ahead_only_use_what_was_known_before() -> None:
    records = _records()
    rows = history.ahead(records, 2)
    # Only these two had a yield two years before, and 2016 has no record.
    keys = list(zip(rows["code"], rows["year"], strict=True))
    assert keys == [("05001", 2012), ("05001", 2014), ("05001", 2016)]
    # What was known in 2010, 2012 and 2014.
    assert rows["lag1"].tolist() == [1.0, 3.0, 9.0]
    assert rows["yield_t_ha"].tolist()[:2] == [3.0, 9.0]
    assert pd.isna(rows["yield_t_ha"].iloc[2])


def test_the_next_year_has_the_features_of_a_tested_year() -> None:
    """The forecast must see what the tested predictions saw."""
    records = _records()
    past = records[records["year"] < 2012]
    upcoming = history.next_year(past, 2012)
    assert upcoming["code"].tolist() == ["05001", "05002"]
    tested = history.history(records)[records["year"] == 2012]
    pd.testing.assert_frame_equal(
        upcoming.loc[upcoming["code"] == "05001", tested.columns],
        tested.reset_index(drop=True),
        check_dtype=False,
    )
