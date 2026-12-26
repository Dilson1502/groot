"""Test the business logic."""

import pytest
from tests import conftest

from src.io.schemas import dataset
from src.transforms import geography
from src.transforms import warming
from src.transforms import zones


def test_distance_between_bogota_and_medellin() -> None:
    km = geography.compute_distance_km(
        dataset.Point(4.61, -74.08), dataset.Point(6.25, -75.56)
    )
    assert km == pytest.approx(245, abs=5)


def test_quantile_interpolates() -> None:
    assert zones.compute_quantile([3, 1, 2], 0.5) == 2
    assert zones.compute_quantile([0, 10], 0.1) == 1


def test_classify_includes_the_cut_in_the_lower_class() -> None:
    assert [zones.classify(v, [0.9, 1]) for v in (0.9, 0.95, 1.1)] == [
        "low",
        "medium",
        "high",
    ]


def test_warming_uses_six_degrees_per_kilometer(
    source: conftest.FakeSource,
) -> None:
    result = warming.convert_to_elevation(0.24, source.read()[1].metadata)
    assert result.degrees_c == pytest.approx(0.6)
    assert result.equivalent_m == 100
