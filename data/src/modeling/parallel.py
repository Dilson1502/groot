"""Spreads independent work among the processors."""

from collections.abc import Callable
from collections.abc import Iterable
from typing import Any

import joblib

from src.config import settings


def starmap[T](
    function: Callable[..., T], calls: Iterable[tuple[Any, ...]]
) -> list[T]:
    """Calls a function many times, in several processes.

    One long list keeps every process busy; several short ones make them wait
    for the slowest call of each list.

    Args:
        function: Function to call.
        calls: Arguments of each call.

    Returns:
        The results, in the order of the calls.
    """
    return joblib.Parallel(n_jobs=settings.WORKERS)(
        joblib.delayed(function)(*arguments) for arguments in calls
    )
