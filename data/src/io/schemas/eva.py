"""Municipal yield records (EVA) after cleaning."""

import dataclasses

import pandas as pd


@dataclasses.dataclass(frozen=True)
class CleanedRecords:
    """Usable records, and discarded records with their reason."""

    valid: pd.DataFrame
    excluded: pd.DataFrame
