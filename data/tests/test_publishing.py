"""Tests of the published names and of the data for the backend."""

import pandas as pd
import pytest

from src.io.schemas import output_contract
from src.services.publishing import serving_dataset
from src.transforms.location import outline


@pytest.mark.parametrize("internal, published", [
    ("coffee", "CAFE"), ("all", "todo"), ("all 2014-2025", "todo 2014-2025"),
    ("without 2019 (retrained)", "sin 2019 (reentrenado)"),
    ("without uniform-adjustment years (retrained)",
     "sin años de ajuste uniforme (reentrenado)"),
    ("2013-2018", "2013-2018"), ("T2M_flowering", "T2M_floracion"),
    ("no_harvest", "sin área cosechada"), ("coca", "coca")])
def test_published_values_can_be_reversed(internal, published):
    assert output_contract.to_published(internal) == published
    assert output_contract.to_internal(published) == internal


def test_restore_reverses_publish():
    table = pd.DataFrame({
        "crop": ["coffee", "cocoa"], "subset": ["all", "without 2019"], "delta_r2": [0.1, 0.2]})
    published = output_contract.publish(table)
    assert list(published.columns) == ["cultivo", "subconjunto", "delta_R2"]
    pd.testing.assert_frame_equal(output_contract.restore(published), table)


def test_topojson_joins_arcs_and_reverses_the_negative_ones():
    topology = {
        "transform": {"scale": [1, 1], "translate": [10, 20]},
        "arcs": [[[0, 0], [2, 0]], [[0, 0], [0, 2], [2, -2]]]}
    # It goes along arc 0 and comes back along arc 1, reversed.
    rings = outline.topojson_rings(topology, {"type": "Polygon", "arcs": [[0, -2]]})
    assert rings == [[[10, 20], [12, 20], [10, 22], [10, 20]]]


@pytest.mark.parametrize("flags, expected", [
    ([""] * 10, "good"), (["copied"] * 3 + [""] * 7, "fair"),
    (["adjusted"] * 5 + [""] * 5, "low"), ([""] * 3, "insufficient")])
def test_data_quality(flags, expected):
    history = [[2010 + i, 1.0, 5, flag] for i, flag in enumerate(flags)]
    assert serving_dataset.data_quality(history) == expected
