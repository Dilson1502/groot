"""Shuffles whole years of climate for the placebo tests."""

import numpy as np
import pandas as pd

from src.io.schemas import modeling


def shuffle_years(table: modeling.ModelingTable, seed: int) -> pd.DataFrame:
    """Gives each year the climate of another one, the same for all municipalities.

    Moving whole years keeps the spatial structure of the climate and only breaks its link
    with the yield of that year.
    """
    years = np.sort(table.rows["year"].unique())
    other = dict(zip(years, np.random.default_rng(seed).permutation(years)))
    keys = pd.MultiIndex.from_arrays([table.rows["code"], table.rows["year"].map(other)])
    shuffled = table.rows.copy()
    columns = list(table.yearly_climate.columns)
    shuffled[columns] = table.yearly_climate.reindex(keys).to_numpy()
    return shuffled
