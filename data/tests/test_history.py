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
