"""Define the municipal yield records (EVA) after cleaning."""

import dataclasses

import pandas as pd


@dataclasses.dataclass(frozen=True)
class CleanedRecords:
    """Separate the valid yield records from the excluded ones.

    Attributes:
        valid: Usable records.
        excluded: Discarded records, with their reason.
    """

    valid: pd.DataFrame
    excluded: pd.DataFrame
