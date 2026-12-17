"""Stage ``onset``: the rainy seasons of each cell, and when each started and ended every year.

The method is that of Dunning, Black and Allan (2016), applied to the run's daily
rainfall (decision 0011):

1. **Regime.** The ratio of the second to the first harmonic of the cell's mean
   annual cycle of daily rainfall. Above 1 the cell has two rainy seasons a year
   (biannual), otherwise one (annual). A cell whose daily rainfall varies by less
   than 1 mm a day (standard deviation) is dry and gets no season.
2. **Climatological seasons.** The cumulative sum of the mean daily rainfall less
   its annual mean. For one season, its minimum is the start and the following
   maximum the end. For two, the sum is smoothed with a 30-day running mean, its
   turning points (lower or higher than the 4 days on each side) are paired, each
   minimum with the next maximum, and the two longest pairs are kept. A season
   that starts between 31 May and 27 October is the second season (in East Africa,
   the short rains); the other is the first.
3. **Each year.** The same cumulative anomaly of that year's daily rainfall, from
   50 days before the climatological start to 50 days after its end (20 for a
   biannual cell). Onset is the day after its minimum, cessation the day of its
   largest value after that.

The paper leaves some choices open. They are made here as follows:

- the mean annual cycle has 365 days; 29 February is left out of it;
- everything about the mean annual cycle is circular: a season may cross 1 January,
  and the running mean wraps round the year;
- harmonics are taken of the mean annual cycle;
- a year is a *season year*: the season belongs to the year in which its
  climatological start falls. Onset and cessation are stored as days after
  1 January of the season year, so a season that runs into the next year has a
  cessation above 365;
- a year whose window reaches outside the daily record, or holds a day without
  data, has no onset;
- where the minimum or maximum lies on the edge of the window, the date is kept and
  flagged, because the true one may lie outside it;
- where the cumulative anomaly falls to the last day of the window, no season began that
  year: it has no onset and is flagged as a failed season, which is not the same as
  missing data.

The output is ``onset.zarr``.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from zarr.types import ArrayV3

from cc4a_hazards import store
from cc4a_hazards.acquire import STORE as DAILY_STORE
from cc4a_hazards.config import RunConfig
from cc4a_hazards.errors import CheckFailedError

log = logging.getLogger(__name__)

STORE = "onset.zarr"
DAYS = 365
DRY_SD_MM = 1.0
BIANNUAL_RATIO = 1.0
PAD_ANNUAL, PAD_BIANNUAL = 50, 20
SMOOTH_DAYS = 30
TURN_DAYS = 4
SECOND_SEASON_STARTS = (150, 299)
"""Days after 1 January, both included: 31 May and 27 October in a year of 365 days."""
ROW_BAND = 16
NO_DATE = -32768

DRY, ANNUAL, BIANNUAL = 0, 1, 2
EDGE_ONSET, EDGE_CESSATION, NO_SEASON = 1, 2, 4

Array = NDArray[np.float64]
Days = NDArray[np.int64]


def day_of_year(dates: NDArray[np.datetime64]) -> Days:
    """Return the day after 1 January, 0 to 364, with 29 February as -1 (left out)."""
    year_start = dates.astype("datetime64[Y]").astype("datetime64[D]")
    doy = (dates - year_start).astype(np.int64)
    year = dates.astype("datetime64[Y]").astype(int) + 1970
    leap = ((year % 4 == 0) & (year % 100 != 0)) | (year % 400 == 0)
    out = doy.copy()
    out[leap & (doy >= 60)] -= 1
    out[leap & (doy == 59)] = -1
    return np.asarray(out, dtype=np.int64)


def mean_cycle(rain: Array, doy: Days) -> Array:
    """Return the mean rainfall of each of the 365 calendar days, ``(365, cells)``."""
    out = np.full((DAYS, *rain.shape[1:]), np.nan)
    for d in range(DAYS):
        pick = rain[doy == d]
        with np.errstate(invalid="ignore"):
            out[d] = np.nanmean(pick, axis=0) if len(pick) else np.nan
    return out


def harmonic_ratio(cycle: Array) -> Array:
    """Return the amplitude of the second harmonic over that of the first."""
    spectrum = np.abs(np.fft.rfft(cycle, axis=0))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.asarray(spectrum[2] / spectrum[1], dtype=np.float64)


def _running_mean(values: Array, width: int) -> Array:
    """Return a centred running mean along axis 0 that wraps round the year."""
    half = width // 2
    padded = np.concatenate([values[-half:], values, values[: width - half - 1]])
    total = np.cumsum(np.concatenate([np.zeros((1, *values.shape[1:])), padded]), axis=0)
    return np.asarray((total[width:] - total[:-width]) / width, dtype=np.float64)


def annual_season(cycle: Array) -> tuple[Days, Days]:
    """Return the start and end of the one climatological season, days after 1 January.

    The end may exceed 364 where the season crosses 1 January.
    """
    anomaly = cycle - cycle.mean(axis=0)
    total = np.cumsum(anomaly, axis=0)
    start = np.argmin(total, axis=0)
    twice = np.cumsum(np.concatenate([anomaly, anomaly]), axis=0)
    cells = np.arange(cycle.shape[1])
    offsets = np.arange(DAYS)[:, None] + start[None, :]
    after = twice[offsets, cells[None, :]]
    end = start + np.argmax(after, axis=0)
    return start.astype(np.int64), end.astype(np.int64)


def biannual_seasons(cycle: Array) -> tuple[Days, Days, Days, Days]:
    """Return start and end of the first and second climatological seasons of each cell.

    Cells without two seasons get -1.
    """
    anomaly = cycle - cycle.mean(axis=0)
    smooth = _running_mean(np.cumsum(anomaly, axis=0), SMOOTH_DAYS)
    lower = np.ones(smooth.shape, dtype=bool)
    higher = np.ones(smooth.shape, dtype=bool)
    for k in range(1, TURN_DAYS + 1):
        for shift in (k, -k):
            other = np.roll(smooth, shift, axis=0)
            lower &= smooth < other
            higher &= smooth > other
    n = cycle.shape[1]
    out = np.full((4, n), -1, dtype=np.int64)
    for cell in range(n):
        minima = np.flatnonzero(lower[:, cell])
        maxima = np.flatnonzero(higher[:, cell])
        if minima.size == 0 or maxima.size == 0:
            continue
        pairs = []
        for m in minima:
            ahead = (maxima - m) % DAYS
            ahead[ahead == 0] = DAYS
            nxt = maxima[np.argmin(ahead)]
            pairs.append((int((nxt - m) % DAYS), int(m), int(m + (nxt - m) % DAYS)))
        pairs.sort(reverse=True)
        if len(pairs) < 2:
            continue
        (_, s1, e1), (_, s2, e2) = pairs[0], pairs[1]
        swap = _is_second(s1) and not _is_second(s2)
        same = _is_second(s1) == _is_second(s2)
        if swap or (same and s2 < s1):
            s1, e1, s2, e2 = s2, e2, s1, e1
        out[:, cell] = (s1, e1, s2, e2)
    return out[0], out[1], out[2], out[3]


def _is_second(start: int) -> bool:
    return SECOND_SEASON_STARTS[0] <= start <= SECOND_SEASON_STARTS[1]


def yearly(
    rain: Array,
    dates: NDArray[np.datetime64],
    mean_daily: Array,
    start: Days,
    end: Days,
    pad: Days,
    year: int,
) -> tuple[Days, Days, NDArray[np.uint8]]:
    """Return onset and cessation in one season year, as days after its 1 January.

    Parameters
    ----------
    rain
        Daily rainfall, ``(day, cell)``, mm, NaN where missing.
    dates
        The day of each step of ``rain``, consecutive.
    mean_daily
        Each cell's mean daily rainfall over the whole year.
    start, end
        The climatological season, days after 1 January in a year of 365 days;
        -1 where the cell has no such season.
    pad
        Days searched before the start and after the end.
    year
        The season year.

    Returns
    -------
    tuple
        Onset and cessation (``NO_DATE`` where not found), and flags: 1 if the
        onset sits on the window's first day, 2 if the cessation sits on its last
        day, 4 if the window is complete but the rainfall anomaly falls all the way
        to its end, so that no season began that year.
    """
    n = rain.shape[1]
    onset = np.full(n, NO_DATE, dtype=np.int64)
    cessation = np.full(n, NO_DATE, dtype=np.int64)
    flags = np.zeros(n, dtype=np.uint8)
    jan1 = int((np.datetime64(f"{year}-01-01") - dates[0]).astype(int))
    has = start >= 0
    first = jan1 + start - pad
    last = jan1 + end + pad
    inside = has & (first >= 0) & (last < len(dates))
    if not inside.any():
        return onset, cessation, flags
    cells = np.flatnonzero(inside)
    length = (last - first + 1)[cells]
    longest = int(length.max())
    steps = np.arange(longest)
    index = np.minimum(first[cells][:, None] + steps[None, :], len(dates) - 1)
    values = rain[index, cells[:, None]] - mean_daily[cells][:, None]
    valid = steps[None, :] < length[:, None]
    complete = ~np.isnan(np.where(valid, values, 0.0)).any(axis=1)
    total = np.cumsum(np.where(valid, np.nan_to_num(values), 0.0), axis=1)
    low = np.argmin(np.where(valid, total, np.inf), axis=1)
    after = np.where(valid & (steps[None, :] > low[:, None]), total, -np.inf)
    high = np.argmax(after, axis=1)
    found = complete & (low < length - 1)
    window_start = (start - pad)[cells]
    onset[cells[found]] = (window_start + low + 1)[found]
    cessation[cells[found]] = (window_start + high)[found]
    edge = np.zeros(cells.size, dtype=np.uint8)
    edge[low == 0] |= EDGE_ONSET
    edge[high == length - 1] |= EDGE_CESSATION
    flags[cells[found]] = edge[found]
    # A complete window whose anomaly falls to its last day: the rains never came.
    flags[cells[complete & ~found]] = NO_SEASON
    return onset, cessation, flags


def _variables(group: zarr.Group) -> dict[str, ArrayV3]:
    plain = ("lat", "lon")
    by_season = ("season", "lat", "lon")
    by_year = ("year", "season", "lat", "lon")
    spec: dict[str, tuple[tuple[str, ...], str, int | None, store.Attrs]] = {
        "regime": (
            plain,
            "uint8",
            None,
            {"long_name": "Rainfall regime: 0 dry, 1 one rainy season, 2 two", "units": "1"},
        ),
        "harmonic_ratio": (
            plain,
            "float32",
            None,
            {"long_name": "Second over first harmonic of the mean annual cycle", "units": "1"},
        ),
        "mean_start": (
            by_season,
            "int16",
            NO_DATE,
            {"long_name": "Climatological season start, days after 1 January", "units": "day"},
        ),
        "mean_end": (
            by_season,
            "int16",
            NO_DATE,
            {
                "long_name": "Climatological season end, days after 1 January",
                "units": "day",
                "comment": "Above 364 where the season ends in the next year.",
            },
        ),
        "onset": (
            by_year,
            "int16",
            NO_DATE,
            {
                "long_name": "Onset of the season, days after 1 January of the season year",
                "units": "day",
            },
        ),
        "cessation": (
            by_year,
            "int16",
            NO_DATE,
            {
                "long_name": "Cessation of the season, days after 1 January of the season year",
                "units": "day",
            },
        ),
        "edge": (
            by_year,
            "uint8",
            None,
            {
                "long_name": "1: onset on first day searched, 2: cessation on last, 4: no season",
                "units": "1",
            },
        ),
    }
    return {
        name: store.add_variable(
            group, name, dims, dtype, (64, 2, 256, 256)[-len(dims) :], fill, attrs
        )
        for name, (dims, dtype, fill, attrs) in spec.items()
    }


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``onset`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished output of ``acquire``, under the key ``"acquire"``.
    out
        Directory to fill.

    Returns
    -------
    dict
        Counts of cells by regime and the share of years with an onset.
    """
    started = time.monotonic()
    daily = zarr.open_group(inputs["acquire"] / DAILY_STORE, mode="r")
    rain_store = store.array_of(daily, "rainfall")
    fill = int(rain_store.fill_value)
    dates = store.dates_of(daily)
    doy = day_of_year(dates)
    # The first and last year are left out: a season can reach into the year around it.
    years = list(range(cfg.first_year + 1, cfg.last_year))
    if len(years) < 1:
        raise CheckFailedError(
            "onset needs at least three years: the first and last are left out, "
            "because a season can reach into the year around it"
        )
    group = store.create(
        out / STORE,
        cfg.grid(),
        None,
        {
            "title": f"Rainy seasons and their onset and cessation, run {cfg.name}",
            "comment": "Decision 0011, after Dunning, Black and Allan (2016).",
        },
    )
    store.add_axis(group, "season", np.array([1, 2], dtype=np.int32), {"long_name": "Season"})
    store.add_axis(group, "year", np.array(years, dtype=np.int32), {"long_name": "Season year"})
    targets = _variables(group)
    nrows = cfg.grid().nrows
    counts = {"dry": 0, "annual": 0, "biannual": 0, "no_data": 0}
    found = np.zeros(2, dtype=np.int64)
    tried = np.zeros(2, dtype=np.int64)
    failed = np.zeros(2, dtype=np.int64)
    for top in range(0, nrows, ROW_BAND):
        band = slice(top, min(top + ROW_BAND, nrows))
        raw = np.asarray(rain_store[:, band])
        rain = raw.astype(np.float64) / 10
        rain[raw == fill] = np.nan
        shape = rain.shape[1:]
        rain = rain.reshape(len(dates), -1)
        land = ~np.isnan(rain).all(axis=0)
        cycle = mean_cycle(rain[:, land], doy)
        ratio = np.full(rain.shape[1], np.nan)
        ratio[land] = harmonic_ratio(cycle)
        sd = np.full(rain.shape[1], np.nan)
        with np.errstate(invalid="ignore"):
            sd[land] = np.nanstd(rain[:, land], axis=0)
        regime = np.full(rain.shape[1], DRY, dtype=np.uint8)
        wet = land & (sd >= DRY_SD_MM)
        regime[wet & (ratio > BIANNUAL_RATIO)] = BIANNUAL
        regime[wet & ~(ratio > BIANNUAL_RATIO)] = ANNUAL
        start = np.full((2, rain.shape[1]), -1, dtype=np.int64)
        end = np.full((2, rain.shape[1]), -1, dtype=np.int64)
        land_index = np.flatnonzero(land)
        one = regime[land] == ANNUAL
        if one.any():
            s, e = annual_season(cycle[:, one])
            start[0, land_index[one]], end[0, land_index[one]] = s, e
        two = regime[land] == BIANNUAL
        if two.any():
            s1, e1, s2, e2 = biannual_seasons(cycle[:, two])
            cells = land_index[two]
            start[0, cells], end[0, cells], start[1, cells], end[1, cells] = s1, e1, s2, e2
            lost = cells[s1 < 0]
            regime[lost] = ANNUAL  # fewer than two turning-point pairs: treated as one season
            if lost.size:
                s, e = annual_season(cycle[:, np.isin(land_index, lost)])
                start[0, lost], end[0, lost] = s, e
        pad = np.where(regime == BIANNUAL, PAD_BIANNUAL, PAD_ANNUAL)
        mean_daily = np.full(rain.shape[1], np.nan)
        mean_daily[land] = np.nanmean(cycle, axis=0)
        onset = np.full((len(years), 2, rain.shape[1]), NO_DATE, dtype=np.int16)
        cessation = np.full_like(onset, NO_DATE)
        edge = np.zeros(onset.shape, dtype=np.uint8)
        for y, year in enumerate(years):
            for k in range(2):
                o, c, f = yearly(rain, dates, mean_daily, start[k], end[k], pad, year)
                onset[y, k], cessation[y, k], edge[y, k] = o, c, f
                tried[k] += int((start[k] >= 0).sum())
                found[k] += int((o != NO_DATE).sum())
                failed[k] += int(((f & NO_SEASON) > 0).sum())
        counts["no_data"] += int((~land).sum())
        counts["dry"] += int((land & (regime == DRY)).sum())
        counts["annual"] += int((regime == ANNUAL).sum())
        counts["biannual"] += int((regime == BIANNUAL).sum())
        targets["regime"][band] = np.where(land, regime, DRY).reshape(shape)
        targets["harmonic_ratio"][band] = ratio.reshape(shape).astype(np.float32)
        targets["mean_start"][:, band] = np.where(start >= 0, start, NO_DATE).reshape(2, *shape)
        targets["mean_end"][:, band] = np.where(start >= 0, end, NO_DATE).reshape(2, *shape)
        targets["onset"][:, :, band] = onset.reshape(len(years), 2, *shape)
        targets["cessation"][:, :, band] = cessation.reshape(len(years), 2, *shape)
        targets["edge"][:, :, band] = edge.reshape(len(years), 2, *shape)
        log.info("onset: rows %d to %d done", band.start, band.stop)
    store.finish(out / STORE)
    return {
        "years": [years[0], years[-1]] if years else [],
        "cells": {name: int(value) for name, value in counts.items()},
        "share_of_seasons_with_an_onset": [
            round(float(found[s] / tried[s]), 3) if tried[s] else None for s in range(2)
        ],
        "share_of_seasons_that_did_not_begin": [
            round(float(failed[s] / tried[s]), 3) if tried[s] else None for s in range(2)
        ],
        "seconds": round(time.monotonic() - started, 1),
        "computed": dt.datetime.now(dt.UTC).date().isoformat(),
    }
