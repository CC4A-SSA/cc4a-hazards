"""Read ground height from the ETOPO 2022 relief model of NOAA.

The model is read at one arc-minute over the network through NOAA's OPeNDAP
server, as plain text, so no netCDF library is needed. Only the box asked for is
transferred, in tiles. A transfer that fails is tried again; one that comes back
empty is an error, not zeros.

Each tile read is kept under ``cache/relief/`` in the data root (``CC4A_HAZARDS_DATA``),
named by its request, so a stage that runs again reads nothing over the network.
Without a data root nothing is kept.

Rows run south to north, as in the model.
"""

from __future__ import annotations

import hashlib
import logging
import math
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

log = logging.getLogger(__name__)

URL = (
    "https://www.ngdc.noaa.gov/thredds/dodsC/global/ETOPO2022/60s/"
    "60s_bed_elev_netcdf/ETOPO_2022_v1_60s_N90W180_bed.nc"
)
STEP = 1 / 60
"""Spacing of the model in degrees. Pixel centres lie half a step inside the edges."""
NROWS, NCOLS = 10800, 21600
TILE = 600
"""Rows and columns per request: ten degrees, about 2.5 MB of text."""
TRIES = 4
CACHE = Path("cache") / "relief"
"""Where tiles are kept, under the data root."""
DATA_ROOT_ENV = "CC4A_HAZARDS_DATA"
AGENT = {"User-Agent": "data-pipeline/1.0"}

Relief = tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]


def row_of(lat: float) -> int:
    """Return the model row whose pixel holds a latitude, counted from the south."""
    return min(max(math.floor((lat + 90) / STEP), 0), NROWS - 1)


def col_of(lon: float) -> int:
    """Return the model column whose pixel holds a longitude, counted from 180 W."""
    return min(max(math.floor((lon + 180) / STEP), 0), NCOLS - 1)


def parse_ascii(text: str, rows: int, cols: int) -> NDArray[np.float64]:
    """Return the values of one array from an OPeNDAP text response.

    The response repeats the request's structure, then one line per row of the
    form ``[i], v, v, ...``. Lines of the coordinate arrays that follow are
    ignored.
    """
    body = text.split("---------------------------------------------", 1)[-1]
    values = np.full((rows, cols), np.nan)
    seen = 0
    for line in body.splitlines():
        if not line.startswith("["):
            continue
        index, _, rest = line.partition(",")
        row = int(index.strip("[] "))
        numbers = np.array([float(v) for v in rest.split(",")])
        if numbers.size != cols or not 0 <= row < rows:
            raise ValueError(f"unexpected line in the relief response: {line[:60]}")
        values[row] = numbers
        seen += 1
        if seen == rows:
            break
    if seen != rows:
        raise ValueError(f"the relief response held {seen} of {rows} rows")
    return values


def _get(url: str) -> str:
    for attempt in range(1, TRIES + 1):
        try:
            request = urllib.request.Request(url, headers=AGENT)
            with urllib.request.urlopen(request, timeout=300) as reply:
                return str(reply.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == TRIES:
                raise
            log.warning("relief: %s, trying again (%d of %d)", error, attempt, TRIES)
            time.sleep(20 * attempt)
    raise AssertionError("unreachable")  # pragma: no cover


def _tile(query: str, rows: int, cols: int) -> NDArray[np.float64]:
    """Read one tile, from the cache if it holds it."""
    root = os.environ.get(DATA_ROOT_ENV)
    kept = None
    if root:
        name = hashlib.sha256(f"{URL}?{query}".encode()).hexdigest()[:24]
        kept = Path(root) / CACHE / f"{name}.npy"
        if kept.is_file():
            tile = np.load(kept)
            if tile.shape == (rows, cols):
                return np.asarray(tile, dtype=np.float64)
    tile = parse_ascii(_get(f"{URL}.ascii?{query}"), rows, cols)
    if kept is not None and np.isfinite(tile).all():
        kept.parent.mkdir(parents=True, exist_ok=True)
        part = kept.with_suffix(".part.npy")
        np.save(part, tile)
        part.rename(kept)
    return tile


def fetch(south: float, north: float, west: float, east: float, stride: int = 1) -> Relief:
    """Return ground height in metres for a box, with the pixel-centre coordinates.

    Parameters
    ----------
    south, north, west, east
        The box in degrees. Every pixel that overlaps it is returned.
    stride
        Take every ``stride``-th pixel, for a coarser read.

    Returns
    -------
    tuple
        Heights ``(row, column)`` with rows from south to north, then the
        latitudes of the rows and the longitudes of the columns.

    Raises
    ------
    ValueError
        If a response is incomplete, or holds no heights.
    """
    first_row, last_row = row_of(south), row_of(north)
    first_col, last_col = col_of(west), col_of(east)
    rows = np.arange(first_row, last_row + 1, stride)
    cols = np.arange(first_col, last_col + 1, stride)
    heights: NDArray[np.float64] = np.empty((rows.size, cols.size))
    for r0 in range(0, rows.size, TILE):
        r1 = min(r0 + TILE, rows.size)
        for c0 in range(0, cols.size, TILE):
            c1 = min(c0 + TILE, cols.size)
            query = f"z.z[{rows[r0]}:{stride}:{rows[r1 - 1]}][{cols[c0]}:{stride}:{cols[c1 - 1]}]"
            heights[r0:r1, c0:c1] = _tile(query, r1 - r0, c1 - c0)
    if not np.isfinite(heights).all() or np.mean(heights == 0) > 0.5:
        raise ValueError("the relief model came back empty")
    lats = (-90 + (rows + 0.5) * STEP).astype(np.float64)
    lons = (-180 + (cols + 0.5) * STEP).astype(np.float64)
    return heights, lats, lons
