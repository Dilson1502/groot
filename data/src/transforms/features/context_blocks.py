"""Other open data that could help the prediction, one block per function.

Each function receives the keys (code, year) and returns columns aligned with them. Data
that change over time enter with a lag of one year: that is what is known before harvest.
"""

import numpy as np
import pandas as pd

from src.transforms import text

_MIN_SOIL_SAMPLES = 5
# Department names used by the Federation that differ from the official ones.
_FEDERATION_DEPARTMENTS = {
    "GUAJIRA": "LA GUAJIRA", "N SANTANDER": "NORTE DE SANTANDER", "VALLE": "VALLE DEL CAUCA",
}


def align(table: pd.DataFrame, records: pd.DataFrame) -> pd.DataFrame:
    """Takes the rows of a (code, year) table that match each record."""
    keys = pd.MultiIndex.from_frame(records[["code", "year"]])
    return table.reindex(keys).set_index(records.index)


def _lagged(series: pd.Series, keys: pd.DataFrame, lag: int = 1) -> np.ndarray:
    index = pd.MultiIndex.from_arrays([keys["code"], keys["year"] - lag])
    return series.reindex(index).to_numpy()


def fixed(table: pd.DataFrame, keys: pd.DataFrame) -> pd.DataFrame:
    """Repeats the fixed attributes of a municipality every year."""
    return table.reindex(keys["code"]).set_index(keys.index)


def soil_medians(soils: pd.DataFrame, municipalities: pd.DataFrame) -> pd.DataFrame:
    """Municipal median of the soil analyses, matched by name."""
    variables = [c for c in soils.columns if c not in ("department", "name")]
    keys = ["department_key", "name_key"]
    soils, municipalities = soils.copy(), municipalities.copy()
    for table in (soils, municipalities):
        table["department_key"] = table["department"].map(text.normalize_name)
        table["name_key"] = table["name"].map(text.normalize_name)
    groups = soils.groupby(keys)
    medians = groups[variables].median()[groups.size() >= _MIN_SOIL_SAMPLES]
    matched = municipalities[["code", *keys]].merge(medians.reset_index(), on=keys)
    return matched.set_index("code")[variables].add_prefix("soil_")


def coca(hectares: pd.Series, keys: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {"coca_ha_prev": np.nan_to_num(_lagged(hectares, keys))}, index=keys.index)


def credit(amounts: pd.Series, keys: pd.DataFrame, previous_area: pd.Series) -> pd.DataFrame:
    """Credit of the previous year per hectare; missing before the source starts."""
    first = amounts.index.get_level_values("year").min()
    per_ha = np.nan_to_num(_lagged(amounts, keys)) / previous_area.clip(lower=1).to_numpy()
    covered = (keys["year"] - 1 >= first).to_numpy()
    return pd.DataFrame(
        {"credit_ha_prev": np.where(covered, per_ha, np.nan)}, index=keys.index)


def prices(monthly: dict[str, pd.Series], keys: pd.DataFrame) -> pd.DataFrame:
    """Price of the previous year against the mean of the three before it (logarithm)."""
    columns = {}
    for name, series in monthly.items():
        yearly = np.log(series.groupby(series.index.year).mean())
        relative = yearly - yearly.shift(1).rolling(3).mean()
        columns[f"price_{name}_prev"] = relative.reindex(keys["year"] - 1).to_numpy()
    return pd.DataFrame(columns, index=keys.index)


def plantation_technology(
    areas: pd.DataFrame, municipalities: pd.DataFrame, keys: pd.DataFrame
) -> pd.DataFrame:
    """Departmental share of traditional and aged coffee, one year earlier."""
    areas = areas.copy()
    names = areas["department"].map(text.normalize_name)
    codes = {
        text.normalize_name(d): c[:2]
        for c, d in zip(municipalities["code"], municipalities["department"])}
    areas["department_code"] = names.replace(_FEDERATION_DEPARTMENTS).map(codes)
    table = areas.dropna(subset=["department_code"]).pivot_table(
        index=["department_code", "year"], columns="technology", values="thousand_ha")
    total = table["Total"].where(table["Total"] > 0)
    index = pd.MultiIndex.from_arrays([keys["code"].str[:2], keys["year"] - 1])
    shares = {
        "traditional_share_prev": table["Tradicional"] / total,
        "aged_share_prev": table["Tecnificado envejecido"] / total}
    return pd.DataFrame(
        {name: share.reindex(index).to_numpy() for name, share in shares.items()},
        index=keys.index)
