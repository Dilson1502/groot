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


def next_year(records: pd.DataFrame, year: int) -> pd.DataFrame:
    """Summarizes the history that is known when a year without data starts.

    Args:
        records: Valid records of one crop, with the columns of `history`.
        year: Year to describe, later than every record.

    Returns:
        Code, year and history features of each municipality with a yield in
        the previous year.
    """
    codes = records.loc[records["year"] == year - 1, "code"].sort_values()
    upcoming = pd.DataFrame({"code": codes, "year": year})
    known = records[
        ["code", "year", "yield_t_ha", "harvested_ha", "planted_ha"]
    ]
    everything = pd.concat([known, upcoming], ignore_index=True)
    features = history(everything)
    is_new = everything["year"] == year
    return pd.concat(
        [everything.loc[is_new, ["code", "year"]], features[is_new]], axis=1
    ).reset_index(drop=True)
