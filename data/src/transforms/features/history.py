"""Features built only from the past of each municipality."""

import numpy as np
import pandas as pd

LAGS = (1, 2, 3)


def history(records: pd.DataFrame) -> pd.DataFrame:
    """Summarizes the earlier years of the municipality of each record.

    Args:
        records: Valid records of one crop (code, year, yield_t_ha,
            harvested_ha, planted_ha).

    Returns:
        History features with the index of `records`.
    """
    by_key = records.set_index(["code", "year"])

    def years_ago(column: str, lag: int) -> np.ndarray:
        """Reads a column of an earlier year.

        Args:
            column: Column of `records`.
            lag: Years to go back.

        Returns:
            One value per record.
        """
        index = pd.MultiIndex.from_arrays([
            records["code"],
            records["year"] - lag,
        ])
        return by_key[column].reindex(index).to_numpy()

    features = pd.DataFrame(
        {f"lag{k}": years_ago("yield_t_ha", k) for k in LAGS},
        index=records.index,
    )
    features["mean3"] = features[[f"lag{k}" for k in LAGS]].mean(axis=1)
    ordered = records.sort_values(["code", "year"])
    past = (
        ordered
        .groupby("code")["yield_t_ha"]
        .shift(1)
        .groupby(ordered["code"])
        .expanding()
    )
    features["past_mean"] = past.mean().droplevel(0)
    features["past_std"] = past.std().droplevel(0)
    features["past_years"] = ordered.groupby("code").cumcount()
    features["log_harvested_prev"] = np.log1p(years_ago("harvested_ha", 1))
    features["log_planted_prev"] = np.log1p(years_ago("planted_ha", 1))
    return features
