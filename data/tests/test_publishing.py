"""Test the published names and the data for the backend."""

import pytest

from src.services.publishing import serving_dataset
from src.transforms.location import outline


def test_topojson_joins_arcs_and_reverses_the_negative_ones() -> None:
    topology = {
        "transform": {"scale": [1, 1], "translate": [10, 20]},
        "arcs": [[[0, 0], [2, 0]], [[0, 0], [0, 2], [2, -2]]],
    }
    # Go along arc 0 and come back along arc 1, reversed.
    rings = outline.convert_to_rings(
        topology, {"type": "Polygon", "arcs": [[0, -2]]}
    )
    assert rings == [[[10, 20], [12, 20], [10, 22], [10, 20]]]


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ([""] * 10, "good"),
        (["copied"] * 3 + [""] * 7, "fair"),
        (["adjusted"] * 5 + [""] * 5, "low"),
        ([""] * 3, "insufficient"),
    ],
)
def test_data_quality(flags: list[str], expected: str) -> None:
    history: list[serving_dataset.HistoryRow] = [
        (2010 + i, 1.0, 5, flag) for i, flag in enumerate(flags)
    ]
    assert serving_dataset.label_quality(history) == expected
