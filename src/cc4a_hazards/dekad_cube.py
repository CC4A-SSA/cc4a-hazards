"""Stage ``dekads``: reduce the daily copy to ten-day steps that can be summed.

The output is ``dekads.zarr``. Every variable in it adds up over time, or is a
maximum, so the value for any run of dekads comes from the stored steps alone:

- rainfall: the total, the number of rain days, the largest daily total;
- maximum temperature: the sum, the largest value, and for each rung of the
  temperature ladder the number of days above it;
- minimum temperature: the sum;
- degree days above each base temperature, from the day's minimum and maximum
  (decision 0015, :mod:`cc4a_hazards.degree_days`);
- for each of the three, the number of days that held data.

A day counts as hot for a rung when its maximum temperature is *above* the
rung, not equal to it. The sources hold whole tenths of a degree, so the
comparison is exact.

Maximum temperature is corrected first: each cell's offset from ``tmax_offset``
(decision 0010), rounded to whole tenths, is subtracted from every day. The setting
``tmax_offset_shift_se`` moves the offset by that many of the cell's standard errors
first, for a sensitivity run. So the
sums, maxima, hot-day counts and degree days are of corrected values. Minimum
temperature is corrected by its own offset, from ``tmin-offset`` (decision 0027),
where the run sets ``tmin_correction``; otherwise by the maximum's offset, as
decision 0015 had it. The setting ``tmax_offset_shift_se`` moves each by its own
standard errors. The daily copies themselves stay faithful copies of the source.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from zarr.types import ArrayV3

from cc4a_hazards import degree_days, store
from cc4a_hazards.acquire import STORE as DAILY_STORE
from cc4a_hazards.acquire import TMIN_STORE
from cc4a_hazards.config import RunConfig
from cc4a_hazards.dekads import DEKADS_PER_YEAR, days_in_dekad, dekad_index, dekad_start
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.tmax_offset import STORE as OFFSET_STORE
from cc4a_hazards.tmax_offset import TMIN_STORE as TMIN_OFFSET_STORE

log = logging.getLogger(__name__)

STORE = "dekads.zarr"
WORKERS = 4
RAIN_DAY_TENTHS = 10
"""A rain day has at least 1 mm, stored as 10 tenths."""
CHUNKS = (DEKADS_PER_YEAR, 256, 256)
"""One year of dekads per chunk, so years are written independently."""
ROW_BAND = 256
"""Rows reduced at a time. A band is one row of chunks, so bands are written
independently, and memory use does not grow with the height of the box."""
NO_COUNT = 255
"""Stored where a count has no value because no day held data."""

NO_DEGREE_DAYS = 65535
"""Stored where degree days have no value because no day held both temperatures."""

_INT32_FILL = -(2**31)
_INT16_FILL = -(2**15)


def reduce_year(
    rain: NDArray[np.int16],
    tmax: NDArray[np.int16],
    rain_fill: int,
    tmax_fill: int,
    dates: NDArray[np.datetime64],
    ladder: tuple[int, ...],
    offset: NDArray[np.int16] | None = None,
    *,
    tmin_offset: NDArray[np.int16] | None = None,
    tmin: NDArray[np.int16] | None = None,
    tmin_fill: int = _INT16_FILL,
    bases: tuple[int, ...] = (),
) -> dict[str, NDArray[np.generic]]:
    """Reduce one calendar year of daily values to its 36 dekads.

    Parameters
    ----------
    rain, tmax
        Stored daily values in tenths, ``(day, row, column)``.
    rain_fill, tmax_fill
        The stored values that mean no data.
    dates
        The day of each step: every day of one calendar year, in order.
    ladder
        Temperature rungs in tenths of a degree.
    offset
        The offset of each cell in tenths, ``(row, column)``, subtracted from
        every day's maximum temperature, and from the minimum unless
        ``tmin_offset`` is given, before they are summed or counted.
    tmin_offset
        The minimum's own offset in tenths, ``(row, column)`` (decision 0027).
    tmin
        Stored daily minimum temperature in tenths, ``(day, row, column)``.
        Without it the minimum temperature and degree-day variables are left out.
    tmin_fill
        The stored value that means no minimum temperature.
    bases
        Degree-day base temperatures in tenths of a degree.

    Returns
    -------
    dict
        One array per output variable, ``(dekad, row, column)``, except
        ``hot_days`` which is ``(dekad, rung, row, column)`` and ``degree_days``
        which is ``(dekad, base, row, column)``. Sums and maxima are in tenths,
        degree days in hundredths. Cells with no valid day in a dekad hold the
        fill value of the variable. ``tmin_above_tmax`` is the number of
        cell-days whose minimum was above the maximum.
    """
    starts = np.flatnonzero(np.diff(dekad_index(dates), prepend=0))
    if starts.size != DEKADS_PER_YEAR:
        raise ValueError(f"expected one calendar year of days, got {dates.size} day(s)")

    rain_ok = rain != rain_fill
    rain_valid = np.add.reduceat(rain_ok, starts, axis=0, dtype=np.uint8)
    rain_zeroed = np.where(rain_ok, rain, 0)
    out: dict[str, NDArray[np.generic]] = {
        "rain_valid_days": rain_valid,
        "rain_sum": np.add.reduceat(rain_zeroed, starts, axis=0, dtype=np.int32),
        "rain_days": np.add.reduceat(
            rain_zeroed >= RAIN_DAY_TENTHS, starts, axis=0, dtype=np.uint8
        ),
        "rain_max": np.maximum.reduceat(np.where(rain_ok, rain, _INT16_FILL), starts, axis=0),
    }
    empty = rain_valid == 0
    out["rain_sum"][empty] = _INT32_FILL
    out["rain_days"][empty] = NO_COUNT

    tmax_ok = tmax != tmax_fill
    if offset is not None:
        tmax = np.where(tmax_ok, tmax - offset, tmax_fill).astype(np.int16)
    tmax_valid = np.add.reduceat(tmax_ok, starts, axis=0, dtype=np.uint8)
    masked = np.where(tmax_ok, tmax, _INT16_FILL)
    out["tmax_valid_days"] = tmax_valid
    out["tmax_sum"] = np.add.reduceat(np.where(tmax_ok, tmax, 0), starts, axis=0, dtype=np.int32)
    out["tmax_max"] = np.maximum.reduceat(masked, starts, axis=0)
    hot = np.empty((DEKADS_PER_YEAR, len(ladder), *tmax.shape[1:]), dtype=np.uint8)
    for k, rung in enumerate(ladder):
        # A no-data day holds the lowest 16-bit value, so it is never above a rung.
        hot[:, k] = np.add.reduceat(masked > rung, starts, axis=0, dtype=np.uint8)
    empty = tmax_valid == 0
    out["tmax_sum"][empty] = _INT32_FILL
    hot[np.broadcast_to(empty[:, None], hot.shape)] = NO_COUNT
    out["hot_days"] = hot
    if tmin is None:
        return out

    tmin_ok = tmin != tmin_fill
    night = tmin_offset if tmin_offset is not None else offset
    if night is not None:
        tmin = np.where(tmin_ok, tmin - night, tmin_fill).astype(np.int16)
    tmin_valid = np.add.reduceat(tmin_ok, starts, axis=0, dtype=np.uint8)
    out["tmin_valid_days"] = tmin_valid
    out["tmin_sum"] = np.add.reduceat(np.where(tmin_ok, tmin, 0), starts, axis=0, dtype=np.int32)
    out["tmin_sum"][tmin_valid == 0] = _INT32_FILL
    both = tmin_ok & tmax_ok
    out["tmin_above_tmax"] = np.array(np.count_nonzero(both & (tmin > tmax)), dtype=np.int64)
    days = np.empty((DEKADS_PER_YEAR, len(bases), *tmax.shape[1:]), dtype=np.uint16)
    ends = [*starts[1:], dates.size]
    for dekad, (first, last) in enumerate(zip(starts, ends, strict=True)):
        ok = both[first:last]
        # No-data days are set to zero and their degree days dropped below.
        low = np.where(ok, tmin[first:last], 0).astype(np.float64) / 10
        high = np.where(ok, tmax[first:last], 0).astype(np.float64) / 10
        empty = ~ok.any(axis=0)
        for k, base in enumerate(bases):
            daily = np.where(ok, degree_days.above(low, high, base / 10), 0.0)
            hundredths = np.minimum(np.rint(daily.sum(axis=0) * 100), NO_DEGREE_DAYS - 1)
            days[dekad, k] = hundredths.astype(np.uint16)
            days[dekad, k][empty] = NO_DEGREE_DAYS
    out["degree_days"] = days
    return out


def _variables(group: zarr.Group, with_degree_days: bool) -> dict[str, ArrayV3]:
    time_lat_lon = ("time", "lat", "lon")
    tenth = {"scale_factor": 0.1, "add_offset": 0.0}
    spec: dict[str, tuple[tuple[str, ...], str, tuple[int, ...], int | None, store.Attrs]] = {
        "rain_sum": (
            time_lat_lon,
            "int32",
            CHUNKS,
            _INT32_FILL,
            {
                "long_name": "Rainfall total in the dekad",
                "standard_name": "precipitation_amount",
                "cell_methods": "time: sum",
                "units": "mm",
                **tenth,
            },
        ),
        "rain_days": (
            time_lat_lon,
            "uint8",
            CHUNKS,
            NO_COUNT,
            {
                "long_name": "Days in the dekad with at least 1 mm of rain",
                "cell_methods": "time: sum",
                "units": "1",
            },
        ),
        "rain_max": (
            time_lat_lon,
            "int16",
            CHUNKS,
            _INT16_FILL,
            {
                "long_name": "Largest daily rainfall in the dekad",
                "standard_name": "precipitation_amount",
                "cell_methods": "time: maximum (interval: 1 day)",
                "units": "mm",
                **tenth,
            },
        ),
        "rain_valid_days": (
            time_lat_lon,
            "uint8",
            CHUNKS,
            None,
            {"long_name": "Days in the dekad with rainfall data", "units": "1"},
        ),
        "tmax_sum": (
            time_lat_lon,
            "int32",
            CHUNKS,
            _INT32_FILL,
            {
                "long_name": "Sum of daily maximum temperature in the dekad",
                "units": "degC",
                "cell_methods": "time: sum (interval: 1 day)",
                "comment": "Divide by tmax_valid_days for the mean.",
                **tenth,
            },
        ),
        "tmax_max": (
            time_lat_lon,
            "int16",
            CHUNKS,
            _INT16_FILL,
            {
                "long_name": "Highest daily maximum temperature in the dekad",
                "standard_name": "air_temperature",
                "cell_methods": "time: maximum",
                "units": "degC",
                **tenth,
            },
        ),
        "tmax_valid_days": (
            time_lat_lon,
            "uint8",
            CHUNKS,
            None,
            {"long_name": "Days in the dekad with temperature data", "units": "1"},
        ),
        "tmin_sum": (
            time_lat_lon,
            "int32",
            CHUNKS,
            _INT32_FILL,
            {
                "long_name": "Sum of daily minimum temperature in the dekad",
                "units": "degC",
                "cell_methods": "time: sum (interval: 1 day)",
                "comment": "Divide by tmin_valid_days for the mean.",
                **tenth,
            },
        ),
        "tmin_valid_days": (
            time_lat_lon,
            "uint8",
            CHUNKS,
            None,
            {"long_name": "Days in the dekad with minimum temperature data", "units": "1"},
        ),
        "hot_days": (
            ("time", "threshold", "lat", "lon"),
            "uint8",
            (CHUNKS[0], 1, CHUNKS[1], CHUNKS[2]),
            NO_COUNT,
            {
                "long_name": "Days in the dekad with maximum temperature above the threshold",
                "standard_name": "number_of_days_with_air_temperature_above_threshold",
                "cell_methods": "time: sum",
                "units": "1",
                "comment": "Strictly above: a day at exactly the threshold is not counted.",
            },
        ),
    }
    if with_degree_days:
        spec["degree_days"] = (
            ("time", "base", "lat", "lon"),
            "uint16",
            (CHUNKS[0], 1, CHUNKS[1], CHUNKS[2]),
            NO_DEGREE_DAYS,
            {
                "long_name": "Degree days above the base temperature in the dekad",
                "standard_name": "integral_wrt_time_of_air_temperature_excess",
                "cell_methods": "time: sum",
                "units": "K d",
                "scale_factor": 0.01,
                "add_offset": 0.0,
                "comment": "Each day follows one sine wave between its minimum and its "
                "maximum, both corrected (decision 0015). Degree days between two bases "
                "are the difference of the two.",
            },
        )
    return {
        name: store.add_variable(group, name, dims, dtype, chunks, fill, attrs)
        for name, (dims, dtype, chunks, fill, attrs) in spec.items()
    }


def _tmin_offset(
    cfg: RunConfig, inputs: Mapping[str, Path]
) -> tuple[NDArray[np.int16] | None, NDArray[np.float64] | None]:
    """Return the minimum's own offset in tenths and in degC, or ``None`` if not set."""
    if "tmin-offset" not in inputs:
        return None, None
    group = zarr.open_group(inputs["tmin-offset"] / TMIN_OFFSET_STORE, mode="r")
    if not group.attrs.get("corrected"):
        return None, None
    offset_c = np.asarray(store.array_of(group, "offset")[:], dtype=np.float64)
    if cfg.tmax_offset_shift_se:
        se = np.asarray(store.array_of(group, "se")[:], dtype=np.float64)
        offset_c = offset_c + cfg.tmax_offset_shift_se * np.nan_to_num(se)
    return np.rint(np.nan_to_num(offset_c) * 10).astype(np.int16), offset_c


def build(cfg: RunConfig, inputs: Mapping[str, Path], out: Path) -> dict[str, JsonValue]:
    """Build the output of the ``dekads`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``acquire``, ``acquire-tmin``, ``tmax-offset`` and,
        where the run has it, ``tmin-offset``, under their names.
    out
        Directory to fill.

    Returns
    -------
    dict
        Sizes and timings, kept in the provenance record.

    Raises
    ------
    CheckFailedError
        If the settings give no temperature ladder, or if the two daily copies
        do not hold the same days and cells.
    """
    ladder = cfg.heat_thresholds_tenths()
    if not ladder:
        raise CheckFailedError(
            "heat_thresholds_c is empty: the dekadal cube needs a temperature ladder"
        )
    daily = zarr.open_group(inputs["acquire"] / DAILY_STORE, mode="r")
    offsets = zarr.open_group(inputs["tmax-offset"] / OFFSET_STORE, mode="r")
    offset_c = np.asarray(store.array_of(offsets, "offset")[:], dtype=np.float64)
    if cfg.tmax_offset_shift_se:
        se = np.asarray(store.array_of(offsets, "se")[:], dtype=np.float64)
        offset_c = offset_c + cfg.tmax_offset_shift_se * np.nan_to_num(se)
    offset = np.rint(np.nan_to_num(offset_c) * 10).astype(np.int16)
    tmin_offset, tmin_offset_c = _tmin_offset(cfg, inputs)
    rain, tmax = store.array_of(daily, "rainfall"), store.array_of(daily, "tmax")
    dates = store.dates_of(daily)
    nights = zarr.open_group(inputs["acquire-tmin"] / TMIN_STORE, mode="r")
    tmin = store.array_of(nights, "tmin")
    if tmin.shape != tmax.shape or not np.array_equal(store.dates_of(nights), dates):
        raise CheckFailedError(
            "the copies of minimum and maximum temperature do not hold the same days and cells"
        )
    bases = cfg.degree_day_bases_tenths()
    years = list(range(cfg.first_year, cfg.last_year + 1))
    steps = [(year, dekad) for year in years for dekad in range(1, DEKADS_PER_YEAR + 1)]
    dekad_dates = np.array([dekad_start(y, d) for y, d in steps], dtype="datetime64[D]")
    lengths = np.array([days_in_dekad(y, d) for y, d in steps], dtype="timedelta64[D]")
    group = store.create(
        out / STORE,
        cfg.grid(),
        dekad_dates,
        {
            "title": f"Dekadal rainfall, temperature and degree days, run {cfg.name}",
            "comment": "Each step is a dekad: days 1-10, 11-20 and 21 to the end of a month. "
            "The time coordinate is the first day of the dekad. Maximum and minimum "
            "temperature are corrected by the offsets of the tmax-offset stage and, "
            "where it is set, the tmin-offset stage (decisions 0010, 0015 and 0027).",
        },
        ends=dekad_dates + lengths - np.timedelta64(1, "D"),
    )
    store.add_axis(
        group,
        "threshold",
        np.array(ladder, dtype=np.float64) / 10,
        {
            "units": "degC",
            "standard_name": "air_temperature",
            "long_name": "Temperature a day's maximum must exceed to count as hot",
        },
    )
    if bases:
        store.add_axis(
            group,
            "base",
            np.array(bases, dtype=np.float64) / 10,
            {
                "units": "degC",
                "standard_name": "air_temperature",
                "long_name": "Base temperature above which degree days are counted",
            },
        )
    targets = _variables(group, bool(bases))
    rain_fill, tmax_fill = int(rain.fill_value), int(tmax.fill_value)
    tmin_fill = int(tmin.fill_value)
    year_of_day = dates.astype("datetime64[Y]").astype(int) + 1970
    started = time.monotonic()

    nrows = cfg.grid().nrows
    expected = {
        "rain_valid_days": rain.attrs.get("cells_with_data"),
        "tmax_valid_days": tmax.attrs.get("cells_with_data"),
        "tmin_valid_days": tmin.attrs.get("cells_with_data"),
    }

    def one_year(position: int) -> tuple[int, int]:
        year = years[position]
        days = np.flatnonzero(year_of_day == year)
        if days.size != (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days:
            raise CheckFailedError(f"the daily copy does not hold every day of {year}")
        span = slice(int(days[0]), int(days[-1]) + 1)
        steps = slice(position * DEKADS_PER_YEAR, (position + 1) * DEKADS_PER_YEAR)
        most, crossed = 0, 0
        with_data = {name: np.zeros(DEKADS_PER_YEAR, dtype=np.int64) for name in expected}
        for top in range(0, nrows, ROW_BAND):
            band = slice(top, min(top + ROW_BAND, nrows))
            reduced = reduce_year(
                np.asarray(rain[span, band]),
                np.asarray(tmax[span, band]),
                rain_fill,
                tmax_fill,
                dates[span],
                ladder,
                offset[band],
                tmin_offset=None if tmin_offset is None else tmin_offset[band],
                tmin=np.asarray(tmin[span, band]),
                tmin_fill=tmin_fill,
                bases=bases,
            )
            crossed += int(reduced.pop("tmin_above_tmax"))
            if not bases:
                del reduced["degree_days"]
            for name, values in reduced.items():
                targets[name][steps, ..., band, :] = values
            most = max(most, int(reduced["tmax_valid_days"].max()))
            for name, cells in with_data.items():
                cells += np.count_nonzero(reduced[name], axis=(1, 2))
        for name, cells in with_data.items():
            if expected[name] is not None and bool((cells != expected[name]).any()):
                dekad = int(np.argmax(cells != expected[name])) + 1
                raise CheckFailedError(
                    f"the daily copy is damaged: in {year}, dekad {dekad}, {name} is above "
                    f"zero in {int(cells[dekad - 1])} cells, where acquire found data in "
                    f"{expected[name]}. Run acquire again with --force"
                )
        log.info("dekads: %d done", year)
        return most, crossed

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(one_year, range(len(years))))
    most_valid = max(most for most, _ in results)
    store.finish(out / STORE)
    return {
        "dekads": int(dekad_dates.size),
        "first_dekad": str(dekad_dates[0]),
        "last_dekad": str(dekad_dates[-1]),
        "thresholds_c": [rung / 10 for rung in ladder],
        "degree_day_bases_c": [base / 10 for base in bases],
        "cell_days_tmin_above_tmax": sum(crossed for _, crossed in results),
        "tmax_offset_shift_se": cfg.tmax_offset_shift_se,
        "tmax_offset_median_c": round(float(np.median(offset[offset != 0])) / 10, 1)
        if bool((offset != 0).any())
        else 0.0,
        "tmin_offset": "own (decision 0027)" if tmin_offset is not None else "maximum's",
        "tmin_offset_median_c": round(float(np.nanmedian(tmin_offset_c)), 2)
        if tmin_offset_c is not None
        else None,
        "most_valid_days_in_a_dekad": most_valid,
        "stored_bytes": store.directory_bytes(out / STORE),
        "seconds": round(time.monotonic() - started, 1),
    }
