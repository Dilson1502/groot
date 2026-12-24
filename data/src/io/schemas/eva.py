"""Municipal yield records (EVA) after cleaning."""

import dataclasses

import pandas as pd


@dataclasses.dataclass(frozen=True)
class CleanedRecords:
    """Yield records after cleaning.

    Attributes:
        valid: Usable records.
        excluded: Discarded records, with their reason.
    """

    valid: pd.DataFrame
    excluded: pd.DataFrame
