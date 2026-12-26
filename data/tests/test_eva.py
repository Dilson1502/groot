"""Test the cleaning and audit of the yield records."""

import json
import pathlib

import pandas as pd
import pytest

from src.config import settings
from src.io import raw_files
from src.io.readers import eva
from src.transforms.eva import audit
from src.transforms.eva import cleaning
from src.transforms.eva import national

_Row = tuple[str, int, float | None, float]


def _build_records(rows: list[_Row]) -> pd.DataFrame:
    """Build coffee records whose planted area is the harvested one.

    Args:
        rows: Code, year, harvested area and production of each record.

    Returns:
        The records.
    """
    table = pd.DataFrame(
        rows, columns=["code", "year", "harvested_ha", "production_t"]
    )
    return table.assign(crop=settings.COFFEE, planted_ha=table["harvested_ha"])


def test_normalize_code_restores_the_leading_zero() -> None:
    assert (
        list(eva.normalize_code(pd.Series(["5001", "05001", 5001])))
        == ["05001"] * 3
    )


def test_clean_records_every_reason() -> None:
    result = cleaning.clean(
        _build_records([
            ("05001", 2010, 100, 90),
            ("05002", 2010, 0, 10),
            ("05003", 2010, 10, 0),
            ("05004", 2010, 10, 40),
            ("05005", 2010, None, 5),
        ])
    )
    assert list(result.valid["code"]) == ["05001"]
    assert result.excluded.set_index("code")["reason"].to_dict() == {
        "05002": cleaning.NO_HARVEST,
        "05003": cleaning.NO_PRODUCTION,
        "05004": cleaning.ABOVE_MAXIMUM,
        "05005": cleaning.NO_HARVEST,
    }


def test_a_scale_jump_needs_several_municipalities_at_once() -> None:
    def build_series(code: str, middle: float) -> list[_Row]:
        """Build three years whose middle one may be an error.

        Args:
            code: Municipality.
            middle: Production of the second year.

        Returns:
            One row per year.
        """
        return [
            (code, 2007, 100, 20),
            (code, 2008, 100, middle),
            (code, 2009, 100, 20),
        ]

    group = [row for i in range(5) for row in build_series(f"2500{i}", 200)]
    result = cleaning.clean(_build_records(group + build_series("05001", 200)))
    assert set(result.excluded["code"]) == {f"2500{i}" for i in range(5)}
    assert set(result.excluded["reason"]) == {cleaning.SCALE_ERROR}


def test_audit_tells_copies_from_uniform_adjustments() -> None:
    rows: list[_Row] = []
    for i in range(10):
        value = 50 + 5 * i
        rows += [
            (f"0500{i}", 2010, 100, value),
            (f"0500{i}", 2011, 100, value),
            (f"0500{i}", 2012, 100, value * 1.2),
        ]
    table = audit.summarize_by_year(
        cleaning.clean(_build_records(rows)).valid
    ).set_index("year")
    assert table.loc[2011, "pct_repeats_yield"] == 100
    assert not table.loc[2011, "uniform_adjustment"]
    assert table.loc[2012, "pct_same_factor"] == 100
    assert table.loc[2012, "uniform_adjustment"]


@pytest.mark.parametrize("new_rows, expected", [(100, 2026), (30, 2025)])
def test_a_partly_published_year_does_not_count(
    tmp_path: pathlib.Path, new_rows: int, expected: int
) -> None:
    rows = [{"a_o": str(y)} for y in (2024, 2025) for _ in range(100)]
    rows += [{"a_o": "2026"}] * new_rows
    (tmp_path / raw_files.EVA_NEW).write_text(
        json.dumps(rows), encoding="utf-8"
    )
    assert eva.find_last_complete_year(tmp_path) == expected


def test_an_outlier_falls_against_both_neighbors() -> None:
    rows: list[_Row] = [
        ("05001", 2019, 100, 100),
        ("05001", 2020, 100, 20),
        ("05001", 2021, 100, 100),
        ("05002", 2019, 100, 100),
        ("05002", 2020, 100, 20),
        ("05002", 2021, 100, 20),
    ]
    table = audit.find_outliers(cleaning.clean(_build_records(rows)).valid)
    assert table[["code", "year"]].values.tolist() == [["05001", 2020]]


def test_expected_change_does_not_use_the_eva_of_the_same_year() -> None:
    months = pd.period_range("2012-01", "2016-12", freq="M")
    monthly = pd.Series(10.0 + months.year - 2012, index=months)
    eva_t = pd.Series({y: 100.0 + y for y in range(2012, 2017)})
    before = national.estimate_change(eva_t, monthly, 2013)
    eva_t[2015] *= 3
    after = national.estimate_change(eva_t, monthly, 2013)
    assert before[2015] == after[2015]
    assert before[2016] != after[2016]
    assert before[2015] == pytest.approx(13 * 12 / (100 + 2014))
