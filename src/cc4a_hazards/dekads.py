"""Dekad calendar helpers.

A dekad is a ten-day step. Each month has three: days 1-10, 11-20 and 21 to the
end of the month, so a year has 36. Dekads are numbered 1 to 36 from January.
"""

from __future__ import annotations

import calendar
import datetime as dt

import numpy as np
from numpy.typing import NDArray

DEKADS_PER_YEAR = 36


def _check(dekad: int) -> None:
    if not 1 <= dekad <= DEKADS_PER_YEAR:
        raise ValueError(f"dekad must be 1..{DEKADS_PER_YEAR}, got {dekad}")


def dekad_of_year(day: dt.date) -> int:
    """Return the dekad (1 to 36) that a date falls in."""
    return (day.month - 1) * 3 + min((day.day - 1) // 10, 2) + 1


def dekad_start(year: int, dekad: int) -> dt.date:
    """Return the first day of a dekad."""
    _check(dekad)
    month, part = divmod(dekad - 1, 3)
    return dt.date(year, month + 1, 1 + 10 * part)


def days_in_dekad(year: int, dekad: int) -> int:
    """Return the number of days in a dekad (8 to 11 for the last of a month)."""
    _check(dekad)
    month, part = divmod(dekad - 1, 3)
    if part < 2:
        return 10
    return calendar.monthrange(year, month + 1)[1] - 20


def dekad_index(dates: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the dekad (1 to 36) of each date in an array.

    Parameters
    ----------
    dates
        Array of ``datetime64`` values at day precision or finer.

    Returns
    -------
    numpy.ndarray
        Dekad numbers, same shape as ``dates``.
    """
    days = dates.astype("datetime64[D]")
    months = days.astype("datetime64[M]")
    month0 = months.astype(np.int64) % 12
    day0 = (days - months.astype("datetime64[D]")).astype(np.int64)
    out: NDArray[np.int64] = month0 * 3 + np.minimum(day0 // 10, 2) + 1
    return out
