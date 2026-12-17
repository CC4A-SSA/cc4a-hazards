"""Degree days above a base temperature, from daily minimum and maximum (decision 0015).

Temperature within a day is taken to follow one sine wave between the day's
minimum and maximum. The degree days of the day are the mean, over the day, of
the temperature above the base. The mean has a closed form, so no hours are
sampled and the result does not depend on when in the day the maximum falls.

Degree days between two temperatures are the difference of the degree days
above each: the days between 8 and 30 degC are those above 8 less those above 30.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

Floats = NDArray[np.float64]


def above(tmin: Floats, tmax: Floats, base: float) -> Floats:
    """Return the degree days above a base on each day, in the units of the inputs.

    With ``m`` the mean of the day's minimum and maximum and ``w`` half their
    difference:

    - minimum at or above the base: ``m - base``, the whole day counts;
    - maximum at or below the base: 0;
    - otherwise ``((m - base) * (pi / 2 - t) + w * cos(t)) / pi`` with
      ``t = arcsin((base - m) / w)``, the mean of the part of the sine wave
      above the base.

    A day whose minimum is above its maximum is treated as a day at its mean
    temperature.

    Parameters
    ----------
    tmin, tmax
        Daily minimum and maximum temperature, any shape, the same units.
    base
        The base temperature, in those units.

    Returns
    -------
    numpy.ndarray
        Degree days of each day, the shape of the inputs. Never negative.
    """
    mean = (tmax + tmin) / 2
    half = np.maximum((tmax - tmin) / 2, 0.0)
    low, high = mean - half, mean + half
    crosses = (low < base) & (high > base)
    safe = np.where(crosses, half, 1.0)
    angle = np.arcsin(np.clip((base - mean) / safe, -1.0, 1.0))
    part = ((mean - base) * (np.pi / 2 - angle) + safe * np.cos(angle)) / np.pi
    out: Floats = np.where(crosses, part, np.maximum(mean - base, 0.0))
    return out
