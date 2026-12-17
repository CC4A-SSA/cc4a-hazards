"""Read the daily source cubes: one reader for every Zarr store the pipeline pins.

The stores hold tenths of a unit as 16-bit integers. They are read as stored,
without decoding to floating point, so that a comparison with a threshold is
exact and the data stays a quarter of the size.

Reader rules, each learned the hard way in the earlier pipeline:

- cut the box by computed integer positions and assert the coordinates there,
  because coordinates carry floating-point noise;
- select days by date, never by position: the time axis counts from 1980 and
  the series starts in 1981;
- never apply the scale factor twice.
"""

from __future__ import annotations

import datetime as dt
import logging
import math
import os
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import zarr
from numpy.typing import NDArray
from zarr.types import ArrayV3

from cc4a_hazards.config import Source
from cc4a_hazards.errors import CheckFailedError
from cc4a_hazards.grid import Grid
from cc4a_hazards.store import array_of, dimension_names

log = logging.getLogger(__name__)

DIMS = ("time", "lat", "lon")
SCALE = 0.1
RETRIES = 5
TOKEN_ENV = "HF_TOKEN"
"""Environment variable holding a Hugging Face access token. Optional."""
HUB = "https://huggingface.co/"
REQUESTS_PER_SECOND = 8.0
"""Ceiling on requests to a remote store. The Hub allows 3,000 per five minutes
without a token, which is 10 a second."""
RATE_LIMITED = 429
RATE_LIMIT_PAUSE = 60.0
_COORD_TOL = 1e-6
_UNITS = re.compile(r"^days since (\d{4}-\d{2}-\d{2})")


@dataclass(frozen=True)
class DailyCube:
    """A daily variable in a source store, opened but not read.

    Parameters
    ----------
    source
        The pinned source it was opened from.
    array
        The stored array: 16-bit integers in tenths of ``units``, dimensions
        ``(time, lat, lon)``, rows north to south.
    dates
        The day of each step along ``time``.
    lats, lons
        Cell-centre coordinates.
    fill
        The stored value that means no data.
    units
        Units after the scale factor is applied, for example ``degC``.
    last_updated
        When the store was last rebuilt, as the store reports it. May be empty.
    """

    source: Source
    array: ArrayV3
    dates: NDArray[np.datetime64]
    lats: NDArray[np.float64]
    lons: NDArray[np.float64]
    fill: int
    units: str
    last_updated: str = ""

    def grid(self) -> Grid:
        """Return the grid of the whole store."""
        res = round(float(self.lons[1] - self.lons[0]), 9)
        return Grid(
            res=res,
            west=round(float(self.lons[0]) - res / 2, 9),
            north=round(float(self.lats[0]) + res / 2, 9),
            ncols=self.lons.size,
            nrows=self.lats.size,
        )


class Throttle:
    """Keep requests to a remote store under a steady rate.

    Parameters
    ----------
    per_second
        The most requests to allow each second, on average.
    """

    def __init__(self, per_second: float = REQUESTS_PER_SECOND) -> None:
        self._per_second = per_second
        self._free_at = 0.0
        self._lock = threading.Lock()

    def wait(self, requests: int) -> float:
        """Pause until ``requests`` more requests fit under the rate. Return the pause."""
        with self._lock:
            now = time.monotonic()
            start = max(now, self._free_at)
            self._free_at = start + requests / self._per_second
        pause = start - now
        if pause > 0:
            time.sleep(pause)
        return pause


def retry[T](action: Callable[[], T], what: str, tries: int = RETRIES) -> T:
    """Run a network read, trying again with a growing pause if it fails.

    A reply that says the rate limit was hit is given a much longer pause.
    """
    for attempt in range(1, tries + 1):
        try:
            return action()
        except Exception as err:
            if attempt == tries:
                raise
            limited = getattr(err, "status", None) == RATE_LIMITED
            pause = RATE_LIMIT_PAUSE * attempt if limited else 2.0**attempt
            log.warning("%s failed (%s), retry %d of %d in %.0fs", what, err, attempt, tries, pause)
            time.sleep(pause)
    raise AssertionError("unreachable")


def _storage_options(location: str) -> dict[str, dict[str, str]] | None:
    """Return the request headers for a location: a Hub token if one is set.

    The token is read from the environment and sent only to the Hub. It is
    never logged or written anywhere. A token raises the Hub's rate limit.
    """
    token = os.environ.get(TOKEN_ENV)
    if token and location.startswith(HUB):
        return {"headers": {"Authorization": f"Bearer {token}"}}
    return None


def is_remote(source: Source) -> bool:
    """Report whether a source is read over the network."""
    return source.url.startswith(("http://", "https://"))


def _decode_dates(values: NDArray[np.integer], units: object, where: str) -> NDArray[np.datetime64]:
    match = _UNITS.match(str(units))
    if match is None:
        raise CheckFailedError(f"{where}: time units {units!r} are not 'days since <date>'")
    base = np.datetime64(match.group(1), "D")
    dates: NDArray[np.datetime64] = base + values.astype("timedelta64[D]")
    if dates.size > 1 and not bool(np.all(np.diff(dates) == np.timedelta64(1, "D"))):
        raise CheckFailedError(f"{where}: the time axis does not step one day at a time")
    return dates


def open_daily(source: Source) -> DailyCube:
    """Open a pinned daily variable and check that it is laid out as expected.

    Parameters
    ----------
    source
        The pinned source.

    Returns
    -------
    DailyCube
        The opened variable. No data values have been read yet.

    Raises
    ------
    CheckFailedError
        If the store is not a north-to-south ``(time, lat, lon)`` cube of
        16-bit tenths on a regular grid with a daily time axis.
    """
    where = source.location()
    options = _storage_options(where)
    group = retry(
        lambda: zarr.open_group(where, mode="r", storage_options=options), f"open {where}"
    )
    try:
        array = array_of(group, source.variable)
    except (KeyError, TypeError) as err:
        raise CheckFailedError(f"{where}: no Zarr version 3 array '{source.variable}'") from err
    attrs = dict(array.attrs)
    problems: list[str] = []
    if dimension_names(array) != DIMS:
        problems.append(f"dimensions {dimension_names(array)}, expected {DIMS}")
    if array.dtype != np.dtype("int16"):
        problems.append(f"type {array.dtype}, expected int16")
    if attrs.get("scale_factor") != SCALE or attrs.get("add_offset", 0.0) != 0.0:
        problems.append(f"scale {attrs.get('scale_factor')}, offset {attrs.get('add_offset')}")
    if problems:
        raise CheckFailedError(f"{where}: {source.variable} has " + "; ".join(problems))

    time_array = array_of(group, "time")
    lat_array = array_of(group, "lat")
    lon_array = array_of(group, "lon")
    days = np.asarray(retry(lambda: time_array[:], "read time axis"))
    lats = np.asarray(retry(lambda: lat_array[:], "read latitudes"), dtype=np.float64)
    lons = np.asarray(retry(lambda: lon_array[:], "read longitudes"), dtype=np.float64)
    dates = _decode_dates(days, time_array.attrs.get("units"), where)
    for name, axis, sign in (("lat", lats, -1.0), ("lon", lons, 1.0)):
        steps = np.diff(axis)
        if (
            steps.size == 0
            or not np.allclose(steps, steps[0], atol=_COORD_TOL)
            or steps[0] * sign <= 0
        ):
            raise CheckFailedError(f"{where}: {name} axis is not regular in the expected direction")
    fill = attrs.get("_FillValue")
    if not isinstance(fill, int):
        raise CheckFailedError(f"{where}: {source.variable} has no whole-number _FillValue")
    if int(array.fill_value) != fill:
        # A chunk the server does not return is filled with the array's fill value.
        # If that were not the no-data value, a lost chunk would read as data.
        raise CheckFailedError(
            f"{where}: {source.variable} fills missing chunks with {array.fill_value}, "
            f"but its no-data value is {fill}"
        )
    return DailyCube(
        source=source,
        array=array,
        dates=dates,
        lats=lats,
        lons=lons,
        fill=fill,
        units=str(attrs.get("units", "")),
        last_updated=str(group.attrs.get("last_updated", "")),
    )


def box_slices(cube: DailyCube, grid: Grid) -> tuple[slice, slice]:
    """Return the row and column slices of a working grid inside a source cube.

    Parameters
    ----------
    cube
        The opened source.
    grid
        The working grid. It must lie on the cube's lattice and inside it.

    Returns
    -------
    tuple
        ``(rows, columns)``.

    Raises
    ------
    CheckFailedError
        If the grid is off the lattice, outside the cube, or the coordinates
        at the computed positions are not the grid's.
    """
    full = cube.grid()
    where = cube.source.location()
    if not grid.is_aligned_with(full):
        raise CheckFailedError(f"{where}: the working grid is not on the source lattice")
    row0 = round((full.north - grid.north) / full.res)
    col0 = round((grid.west - full.west) / full.res)
    rows = slice(row0, row0 + grid.nrows)
    cols = slice(col0, col0 + grid.ncols)
    if row0 < 0 or col0 < 0 or rows.stop > full.nrows or cols.stop > full.ncols:
        raise CheckFailedError(f"{where}: the working grid reaches outside the source")
    if not (
        np.allclose(cube.lats[rows], grid.lats(), atol=_COORD_TOL)
        and np.allclose(cube.lons[cols], grid.lons(), atol=_COORD_TOL)
    ):
        raise CheckFailedError(f"{where}: coordinates at the computed window are not the grid's")
    return rows, cols


def day_slice(cube: DailyCube, first_year: int, last_year: int) -> slice:
    """Return the slice of the time axis that covers whole years.

    Raises
    ------
    CheckFailedError
        If any day of the years asked for is absent from the source.
    """
    first = np.datetime64(dt.date(first_year, 1, 1), "D")
    last = np.datetime64(dt.date(last_year, 12, 31), "D")
    if first < cube.dates[0] or last > cube.dates[-1]:
        raise CheckFailedError(
            f"{cube.source.location()}: holds {cube.dates[0]} to {cube.dates[-1]}, "
            f"which does not cover {first_year} to {last_year}"
        )
    start = int((first - cube.dates[0]) / np.timedelta64(1, "D"))
    stop = int((last - cube.dates[0]) / np.timedelta64(1, "D")) + 1
    return slice(start, stop)


def chunks_in(cube: DailyCube, days: slice, rows: slice, cols: slice) -> int:
    """Return the number of source chunks a block touches: one request each."""
    count = 1
    for span, size in zip((days, rows, cols), cube.array.chunks, strict=True):
        count *= math.ceil(span.stop / size) - span.start // size
    return count


def read_block(
    cube: DailyCube, days: slice, rows: slice, cols: slice, throttle: Throttle | None = None
) -> NDArray[np.int16]:
    """Read a block of stored values, with retries.

    Parameters
    ----------
    cube
        The opened source.
    days, rows, cols
        The block to read.
    throttle
        Shared between the readers of a run, to keep a remote store's rate limit.
    """
    if throttle is not None:
        throttle.wait(chunks_in(cube, days, rows, cols))
    block = retry(lambda: cube.array[days, rows, cols], f"read days {days.start}:{days.stop}")
    return np.asarray(block, dtype=np.int16)
