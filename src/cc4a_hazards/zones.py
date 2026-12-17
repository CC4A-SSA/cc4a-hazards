"""CC4A warmth bands: the one definition (decision 0028; the CC4A zones work, its decision 0001).

A cell's warmth is its growing degree days above 0 degC a year over the climate years
(1991 to 2020), worked out from the dekadal cube, as a mean daily temperature (divided
by 365.25). The bands are:

==== =======================
Code Mean daily temperature
==== =======================
1    15 degC or less
2    above 15, up to 20 degC
3    above 20, up to 25 degC
4    above 25 degC
0    no value
==== =======================

The degree days are those of the ``dekads`` stage (one sine wave a day between the
corrected minimum and maximum, decision 0015), at base 0 degC. The yearly total is built
per dekad of the year, so a missing day does not bias it: for each of the 36 dekads, the
degree days summed over the years divided by the days with both temperatures summed over
the years gives a mean daily value, which is multiplied by the dekad's mean length over
the years and summed over the 36.

The calendar uses the bands for the trial medians of cycle length; the CC4A zones work
imports these functions, so the two cannot drift apart.
"""

from __future__ import annotations

import numpy as np
import zarr
from numpy.typing import NDArray

from cc4a_hazards import store
from cc4a_hazards.dekad_cube import NO_DEGREE_DAYS
from cc4a_hazards.dekads import DEKADS_PER_YEAR, days_in_dekad
from cc4a_hazards.errors import CheckFailedError

CLIMATE_YEARS = (1991, 2020)
"""The current WMO normal period."""
WARMTH_BASE_C = 0.0
WARMTH_BANDS_C = (15.0, 20.0, 25.0)
"""Upper limits of bands 1 to 3, included in the band (FAO's 15 and 20 degC; 25 degC splits
the hot lowlands)."""
YEAR_DAYS = 365.25
NO_ZONE = 0

Floats = NDArray[np.float64]


def dekad_mean_lengths(first_year: int, last_year: int) -> Floats:
    """Return the mean length in days of each of the 36 dekads over the years.

    For 1991 to 2020 the third dekad of February is 8 + 8/30 days (eight leap years).
    """
    years = range(first_year, last_year + 1)
    lengths = [np.mean([days_in_dekad(y, d) for y in years]) for d in range(1, DEKADS_PER_YEAR + 1)]
    return np.asarray(lengths, dtype=np.float64)


def per_dekad_of_year(total: Floats, days: Floats) -> Floats:
    """Return the mean daily value for each dekad of the year.

    Parameters
    ----------
    total, days
        Sums and valid days per dekad, ``(step, ...)``, whole years from January.

    Returns
    -------
    numpy.ndarray
        ``(36, ...)``; ``nan`` where a dekad of the year has no valid day in any year.
    """
    if total.shape[0] % DEKADS_PER_YEAR:
        raise ValueError("the steps must cover whole years")
    shape = (total.shape[0] // DEKADS_PER_YEAR, DEKADS_PER_YEAR, *total.shape[1:])
    summed = np.where(days > 0, total, 0.0).reshape(shape).sum(axis=0)
    counted = days.reshape(shape).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        out: Floats = np.where(counted > 0, summed / counted, np.nan)
    return out


def yearly_degree_days(
    cube: zarr.Group,
    rows: slice,
    base_c: float = WARMTH_BASE_C,
    years: tuple[int, int] = CLIMATE_YEARS,
) -> Floats:
    """Return the mean yearly degree days above a base, for a band of rows of the cube.

    Parameters
    ----------
    cube
        The output store of the ``dekads`` stage.
    rows
        The rows to read.
    base_c
        A base the cube holds degree days for.
    years
        First and last climate year; the cube must hold every dekad of them.

    Raises
    ------
    CheckFailedError
        If the cube lacks the base or a dekad of the years.
    """
    bases = (
        [round(float(b), 1) for b in np.asarray(store.array_of(cube, "base")[:])]
        if "base" in cube
        else []
    )
    if round(base_c, 1) not in bases:
        raise CheckFailedError(
            f"the dekadal cube has no degree days above {base_c} degC: add it to "
            "degree_day_bases_c and run dekads again"
        )
    dates = store.dates_of(cube)
    year_of = dates.astype("datetime64[Y]").astype(int) + 1970
    steps = np.flatnonzero((year_of >= years[0]) & (year_of <= years[1]))
    if steps.size != (years[1] - years[0] + 1) * DEKADS_PER_YEAR:
        raise CheckFailedError(
            f"the dekadal cube does not hold every dekad of {years[0]}-{years[1]}"
        )
    span = slice(int(steps[0]), int(steps[-1]) + 1)
    raw = np.asarray(store.array_of(cube, "degree_days")[span, bases.index(round(base_c, 1)), rows])
    held = raw != NO_DEGREE_DAYS
    tmax_days = np.asarray(store.array_of(cube, "tmax_valid_days")[span, rows], dtype=np.float64)
    tmin_days = np.asarray(store.array_of(cube, "tmin_valid_days")[span, rows], dtype=np.float64)
    days = np.where(held, np.minimum(tmax_days, tmin_days), 0.0)
    total = np.where(held, raw, 0).astype(np.float64) / 100
    rate = per_dekad_of_year(total, days)
    length = dekad_mean_lengths(*years).reshape(DEKADS_PER_YEAR, *([1] * (rate.ndim - 1)))
    out: Floats = (rate * length).sum(axis=0)
    return out


def warmth_band(mean_c: Floats) -> NDArray[np.uint8]:
    """Return the warmth band (1 to 4) of each mean daily temperature; 0 where it is ``nan``."""
    band = np.searchsorted(np.asarray(WARMTH_BANDS_C), np.nan_to_num(mean_c), side="left") + 1
    return np.where(np.isfinite(mean_c), band, NO_ZONE).astype(np.uint8)


def warmth_bands(
    cube: zarr.Group, rows: slice, years: tuple[int, int] = CLIMATE_YEARS
) -> NDArray[np.uint8]:
    """Return the warmth band of every cell in a band of rows of the dekadal cube."""
    return warmth_band(yearly_degree_days(cube, rows, WARMTH_BASE_C, years) / YEAR_DAYS)
