"""Stage ``tmax_offset``: the offset of the temperature source in every cell.

Decision 0010. CHIRTS-ERA5 daily maximum temperature has the right day-to-day
weather and trend but, in places, the wrong long-term level. This stage
estimates, for every cell of the run's box, how far the source's level lies
above the stations (the offset, in degC), so that ``dekads`` can subtract it.

The estimate is a regression-kriging, fitted on a table of station offsets:

1. a ridge regression of the offsets on thirteen values that describe a cell
   (``FEATURES``): its position; from the run's daily copy and the source's
   daily minimum, over the years set in ``tmax_correction``, its mean daily
   maximum and minimum, the range of its monthly means, the spread of its daily
   maxima, its mean daily range, yearly rainfall and share of rain days; from
   the ETOPO 2022 relief model, its height, the roughness of the ground around it
   and the distance to the sea; and the station's height less its cell's, which
   is 0 for a cell;
2. kriging of the regression's errors at the stations, with a Matérn covariance
   and a noise term fitted to them.

The output is ``tmax_offset.zarr``: ``offset``, ``se`` (the standard error of the
cell's correction) and ``se_station`` (the standard error for a station in the
cell, which also holds the noise between a point and its cell).

The values describing a cell are worked out by the same code for the station
table (``scripts/station_covariates.py``) and here. At stations inside the box
the two are compared, and the stage stops if they differ: the table was then
made with other sources, years or code.

Without ``tmax_correction`` in the settings the offset is 0 everywhere, and the
store says so.

The same model, fitted on a table of the minimum's own station offsets
(``tmin_correction``), gives the stage ``tmin-offset`` and ``tmin_offset.zarr``
(decision 0027). That stage reads the daily minimum from the run's own copy
(``acquire-tmin``), not from the source.
"""

from __future__ import annotations

import csv
import hashlib
import logging
import math
import time
import warnings
from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import zarr
from numpy.typing import NDArray
from pydantic import JsonValue
from scipy import ndimage
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from zarr.types import ArrayV3

from cc4a_hazards import relief, store
from cc4a_hazards.acquire import STORE as DAILY_STORE
from cc4a_hazards.acquire import TMIN_STORE as NIGHTS_STORE
from cc4a_hazards.config import RunConfig, TmaxCorrection, data_root
from cc4a_hazards.errors import CheckFailedError, MissingInputError
from cc4a_hazards.sources import Throttle, open_daily, read_block

log = logging.getLogger(__name__)

STORE = "tmax_offset.zarr"
TMIN_STORE = "tmin_offset.zarr"
INPUTS = "inputs"
FEATURES = (
    "lat",
    "lon",
    "tmax_mean",
    "tmax_range",
    "tmax_sd",
    "tmin_mean",
    "dtr_mean",
    "rain_mm",
    "rain_days",
    "cell_height_m",
    "height_diff_m",
    "roughness_m",
    "log_coast_km",
)
ROUGH_DEG = 0.25
"""Roughness is the spread of ground height within this distance of a cell's centre."""
COAST_BOX = (-37.0, 29.0, -27.0, 61.0)
"""South, north, west, east: the box in which the nearest sea is looked for."""
COAST_STRIDE = 3
"""The sea is found on every third pixel of the relief model, about 5.5 km."""
EARTH_KM = 6371.0
EDGE = 1e-7
"""Degrees. Far below a pixel, far above rounding error."""
SEED = 20261124
TMIN_MIN_RANGE_KM = 150.0
"""Shortest kriging range allowed for the minimum (decision 0027): about the median
distance between neighbouring stations of its table (146 km). Left free, the fit
chooses 17 km with no noise, which copies each station's own siting into its cell."""
PREDICT_BLOCK = 20_000
TOLERANCE = {
    "tmax_mean": 0.01,
    "tmax_range": 0.01,
    "tmax_sd": 0.01,
    "tmin_mean": 0.01,
    "dtr_mean": 0.01,
    "rain_mm": 1.0,
    "rain_days": 0.001,
    "cell_height_m": 1.0,
    "roughness_m": 1.0,
    "coast_km": 0.5,
}
"""How far a value at a station's cell may differ from the station table."""
CHUNKS = (256, 256)

Array = NDArray[np.float64]
Fetch = Callable[[float, float, float, float, int], relief.Relief]


def decode(raw: NDArray[np.integer], fill: int) -> Array:
    """Return stored tenths as degC or mm, with no-data as NaN."""
    out = raw.astype(np.float64) / 10
    out[raw == fill] = np.nan
    return out


class CellValues:
    """Running sums for the values from the daily sources, over any cells.

    Feed it blocks of days, ``(day, ...)``, in any order; read the values with
    :meth:`values`. The arrays may have any shape after the day axis: a grid of
    cells or a list of stations.
    """

    def __init__(self, shape: tuple[int, ...]) -> None:
        """Start empty sums for cells of the given shape."""
        zeros = np.zeros((12, *shape))
        self.n, self.sum, self.squares = zeros.copy(), zeros.copy(), zeros.copy()
        self.tmin_n, self.tmin_sum = np.zeros(shape), np.zeros(shape)
        self.range_n, self.range_sum = np.zeros(shape), np.zeros(shape)
        self.rain_n, self.rain_sum, self.rain_days = (np.zeros(shape) for _ in range(3))

    def add(self, tmax: Array, tmin: Array, rain: Array, months: NDArray[np.integer]) -> None:
        """Add a block of days. ``months`` holds the calendar month, 0 to 11, of each day."""
        for m in np.unique(months):
            pick = months == m
            values = tmax[pick]
            ok = np.isfinite(values)
            self.n[m] += ok.sum(axis=0)
            self.sum[m] += np.where(ok, values, 0).sum(axis=0)
            self.squares[m] += np.where(ok, values**2, 0).sum(axis=0)
        ok = np.isfinite(tmin)
        self.tmin_n += ok.sum(axis=0)
        self.tmin_sum += np.where(ok, tmin, 0).sum(axis=0)
        both = np.isfinite(tmax) & ok
        self.range_n += both.sum(axis=0)
        self.range_sum += np.where(both, tmax - tmin, 0).sum(axis=0)
        ok = np.isfinite(rain)
        self.rain_n += ok.sum(axis=0)
        self.rain_sum += np.where(ok, rain, 0).sum(axis=0)
        self.rain_days += (ok & (np.where(ok, rain, 0) >= 1)).sum(axis=0)

    def values(self) -> dict[str, Array]:
        """Return the seven values; NaN where a cell had no data."""
        with np.errstate(invalid="ignore", divide="ignore"):
            monthly = self.sum / self.n
            total = self.n.sum(axis=0)
            spread = (self.squares - self.n * monthly**2).sum(axis=0) / total
            return {
                "tmax_mean": self.sum.sum(axis=0) / total,
                "tmax_range": monthly.max(axis=0) - monthly.min(axis=0),
                "tmax_sd": np.sqrt(np.maximum(spread, 0)),
                "tmin_mean": self.tmin_sum / self.tmin_n,
                "dtr_mean": self.range_sum / self.range_n,
                "rain_mm": self.rain_sum / self.rain_n * 365.25,
                "rain_days": self.rain_days / self.rain_n,
            }


def relief_values(
    heights: Array, zlats: Array, zlons: Array, lats: Array, lons: Array, res: float
) -> dict[str, Array]:
    """Return the height of each cell and the roughness of the ground around it.

    Parameters
    ----------
    heights, zlats, zlons
        The relief model, rows from south to north, and its pixel centres.
    lats, lons
        Centres of the cells, one entry per cell.
    res
        Size of a cell in degrees.

    Returns
    -------
    dict
        ``cell_height_m``: the mean of the pixels whose centres lie in the cell;
        ``roughness_m``: the standard deviation of the pixels within
        ``ROUGH_DEG`` of the cell's centre, edges included.
    """
    height = np.empty(lats.size)
    rough = np.empty(lats.size)
    half = res / 2
    for i, (lat, lon) in enumerate(zip(lats, lons, strict=True)):
        rs = np.searchsorted(zlats, [lat - half, lat + half])
        cs = np.searchsorted(zlons, [lon - half, lon + half])
        height[i] = heights[rs[0] : rs[1], cs[0] : cs[1]].mean()
        # For 0.05 degree cells the window's edges fall exactly on pixel centres, so
        # the edges are widened by a hair: rounding must not decide which pixels count.
        r0 = np.searchsorted(zlats, lat - ROUGH_DEG - EDGE, side="left")
        r1 = np.searchsorted(zlats, lat + ROUGH_DEG + EDGE, side="right")
        c0 = np.searchsorted(zlons, lon - ROUGH_DEG - EDGE, side="left")
        c1 = np.searchsorted(zlons, lon + ROUGH_DEG + EDGE, side="right")
        rough[i] = heights[r0:r1, c0:c1].std()
    return {"cell_height_m": height, "roughness_m": rough}


def sea_mask(heights: Array) -> NDArray[np.bool_]:
    """Return the sea: ground at or below 0 m that is joined to the edge of the box.

    Inland depressions and deep lake floors, such as Lake Tanganyika's, are not sea.
    """
    low, _ = ndimage.label(heights <= 0)
    edge = np.unique(np.concatenate([low[0], low[-1], low[:, 0], low[:, -1]]))
    return np.isin(low, edge[edge > 0])


class Coast:
    """Distance to the nearest sea, from a coarse read of the relief model over Africa."""

    def __init__(self, fetch: Fetch = relief.fetch) -> None:
        """Read the relief model and find the nearest sea pixel to every pixel."""
        heights, self.lats, self.lons = fetch(*COAST_BOX, COAST_STRIDE)
        sea = sea_mask(heights)
        if not sea.any():
            raise CheckFailedError("no sea found in the relief model around Africa")
        _, (self.near_r, self.near_c) = ndimage.distance_transform_edt(~sea, return_indices=True)

    def distance_km(self, lats: Array, lons: Array) -> Array:
        """Return the distance from each point to the nearest sea pixel's centre."""
        # The pixel holding each point; a point on a pixel edge goes to the north or east.
        r = np.clip(np.searchsorted(self.lats, lats + EDGE), 1, self.lats.size - 1)
        r -= np.abs(self.lats[r - 1] - lats) < np.abs(self.lats[r] - lats) - 2 * EDGE
        c = np.clip(np.searchsorted(self.lons, lons + EDGE), 1, self.lons.size - 1)
        c -= np.abs(self.lons[c - 1] - lons) < np.abs(self.lons[c] - lons) - 2 * EDGE
        sea_lat = np.radians(self.lats[self.near_r[r, c]])
        sea_lon = np.radians(self.lons[self.near_c[r, c]])
        a, b = np.radians(lats), np.radians(lons)
        cos = np.sin(a) * np.sin(sea_lat) + np.cos(a) * np.cos(sea_lat) * np.cos(b - sea_lon)
        return np.asarray(EARTH_KM * np.arccos(np.clip(cos, -1, 1)), dtype=np.float64)


def unit_vectors(lats: Array, lons: Array) -> Array:
    """Return points on a sphere of the Earth's radius, in km."""
    a, b = np.radians(lats), np.radians(lons)
    return EARTH_KM * np.column_stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)])


def feature_matrix(values: Mapping[str, Array]) -> Array:
    """Return the values in ``FEATURES`` order, one row per cell or station."""
    columns = []
    for name in FEATURES:
        if name == "log_coast_km":
            columns.append(np.log1p(values["coast_km"]))
        else:
            columns.append(values[name])
    return np.column_stack(columns).astype(np.float64)


def station_matrix(stations: list[dict[str, str]]) -> Array:
    """Return the values describing each station's cell, from the station table."""
    names = [n for n in FEATURES if n != "log_coast_km"] + ["coast_km"]
    return feature_matrix({n: np.array([float(r[n]) for r in stations]) for n in names})


class OffsetModel:
    """Regression-kriging of station offsets (decision 0010)."""

    def __init__(self, min_range_km: float = 10.0) -> None:
        """Set up an unfitted model, with the shortest kriging range allowed."""
        self.ridge: Pipeline = make_pipeline(
            StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))
        )
        kernel = ConstantKernel(1.0, (1e-2, 1e2)) * Matern(
            length_scale=max(200.0, min_range_km),
            length_scale_bounds=(min_range_km, 3000.0),
            nu=1.5,
        ) + WhiteKernel(0.5, (1e-3, 1e1))
        self.gp = GaussianProcessRegressor(kernel, random_state=SEED)
        self.noise = 0.0
        self.explained = 0.0
        self.warnings: list[str] = []

    def fit(self, x: Array, y: Array) -> OffsetModel:
        """Fit on stations: ``x`` from :func:`feature_matrix`, ``y`` the offsets."""
        self.ridge.fit(x, y)
        errors = y - np.asarray(self.ridge.predict(x), dtype=np.float64)
        self.explained = float(1 - errors.var() / y.var())
        with warnings.catch_warnings(record=True) as caught:
            # A fitted value at the edge of its range is worth knowing, not a failure:
            # where the regression leaves no pattern between stations, the spatial
            # part of the kriging goes to its lower bound and the estimate is the
            # regression alone. It is kept in the provenance record.
            warnings.simplefilter("always", ConvergenceWarning)
            self.gp.fit(unit_vectors(x[:, 0], x[:, 1]), errors)
        self.warnings = [str(w.message) for w in caught if w.category is ConvergenceWarning]
        self.noise = float(self.gp.kernel_.k2.noise_level)
        return self

    def predict(self, x: Array) -> tuple[Array, Array, Array]:
        """Return the offset, the cell's standard error and a station's, for each row."""
        offset = np.empty(len(x))
        se_station = np.empty(len(x))
        for start in range(0, len(x), PREDICT_BLOCK):
            part = slice(start, start + PREDICT_BLOCK)
            mean, sd = self.gp.predict(unit_vectors(x[part, 0], x[part, 1]), return_std=True)
            offset[part] = np.asarray(self.ridge.predict(x[part]), dtype=np.float64) + mean
            se_station[part] = sd
        se = np.sqrt(np.maximum(se_station**2 - self.noise, 0.0))
        return offset, se, se_station

    def summary(self) -> dict[str, JsonValue]:
        """Return what was fitted, for the provenance record."""
        kernel = self.gp.kernel_
        return {
            "ridge_alpha": float(self.ridge[-1].alpha_),
            "variance_explained_by_regression": round(self.explained, 3),
            "kriging_sd_c": round(math.sqrt(float(kernel.k1.k1.constant_value)), 3),
            "kriging_range_km": round(float(kernel.k1.k2.length_scale), 1),
            "noise_sd_c": round(math.sqrt(self.noise), 3),
            "fit_warnings": list(self.warnings),
        }


def read_stations(fix: TmaxCorrection) -> list[dict[str, str]]:
    """Return the station table, after checking its SHA-256.

    Raises
    ------
    MissingInputError
        If the table is not under ``inputs/`` in the data root.
    CheckFailedError
        If its SHA-256 differs from the one in the settings.
    """
    path = data_root() / INPUTS / fix.stations
    if not path.is_file():
        raise MissingInputError(f"the station table {path} is missing")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != fix.sha256:
        raise CheckFailedError(
            f"the station table {path} has SHA-256 {digest}, not {fix.sha256} as the settings say"
        )
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _variables(group: zarr.Group, corrected: bool, what: str) -> dict[str, ArrayV3]:
    dims = ("lat", "lon")
    note = "" if corrected else "No correction was set: the offset is 0 on land."
    spec = {
        "offset": f"Offset of the daily {what} temperature source: source less stations",
        "se": "Standard error of the cell's offset",
        "se_station": "Standard error for a station in the cell",
    }
    return {
        name: store.add_variable(
            group,
            name,
            dims,
            "float32",
            CHUNKS,
            None,
            {"long_name": text, "units": "degC", **({"comment": note} if note else {})},
        )
        for name, text in spec.items()
    }


def build(
    cfg: RunConfig, inputs: Mapping[str, Path], out: Path, fetch: Fetch = relief.fetch
) -> dict[str, JsonValue]:
    """Build the output of the ``tmax_offset`` stage.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished output of ``acquire``, under the key ``"acquire"``.
    out
        Directory to fill.
    fetch
        Reads the relief model. Tests pass their own.

    Returns
    -------
    dict
        What was fitted and what came out, kept in the provenance record.

    Raises
    ------
    CheckFailedError
        If the station table does not match the values worked out here.
    """
    daily = zarr.open_group(inputs["acquire"] / DAILY_STORE, mode="r")
    return _estimate(
        cfg, cfg.tmax_correction, daily, None, out / STORE, "maximum", "0010", fetch, 10.0
    )


def build_tmin(
    cfg: RunConfig, inputs: Mapping[str, Path], out: Path, fetch: Fetch = relief.fetch
) -> dict[str, JsonValue]:
    """Build the output of the ``tmin-offset`` stage (decision 0027).

    As :func:`build`, but fitted on the minimum's own station table
    (``tmin_correction``), and with the daily minimum read from the run's copy.

    Parameters
    ----------
    cfg
        The run settings.
    inputs
        The finished outputs of ``acquire`` and ``acquire-tmin``, under their names.
    out
        Directory to fill.
    fetch
        Reads the relief model. Tests pass their own.
    """
    daily = zarr.open_group(inputs["acquire"] / DAILY_STORE, mode="r")
    nights = zarr.open_group(inputs["acquire-tmin"] / NIGHTS_STORE, mode="r")
    return _estimate(
        cfg,
        cfg.tmin_correction,
        daily,
        nights,
        out / TMIN_STORE,
        "minimum",
        "0027",
        fetch,
        TMIN_MIN_RANGE_KM,
    )


def _estimate(
    cfg: RunConfig,
    fix: TmaxCorrection | None,
    daily: zarr.Group,
    nights: zarr.Group | None,
    path: Path,
    what: str,
    decision: str,
    fetch: Fetch,
    min_range_km: float,
) -> dict[str, JsonValue]:
    """Fit the model on a station table and write the offset of every land cell."""
    started = time.monotonic()
    tmax = store.array_of(daily, "tmax")
    land = np.asarray(tmax[0]) != int(tmax.fill_value)
    grid = cfg.grid()
    group = store.create(
        path,
        grid,
        None,
        {
            "title": f"Offset of daily {what} temperature, run {cfg.name}",
            "comment": f"Decision {decision}. Subtract offset from the source to correct it.",
            "corrected": int(fix is not None),
        },
    )
    targets = _variables(group, fix is not None, what)
    if fix is None:
        zero = np.where(land, 0.0, np.nan).astype(np.float32)
        targets["offset"][:] = zero
        targets["se"][:] = zero
        targets["se_station"][:] = zero
        store.finish(path)
        return {"corrected": False}

    stations = read_stations(fix)
    model = OffsetModel(min_range_km).fit(
        station_matrix(stations), np.array([float(r["bias"]) for r in stations])
    )
    values = _cell_values(cfg, fix, daily, land, nights)
    lats, lons = np.meshgrid(grid.lats(), grid.lons(), indexing="ij")
    heights, zlats, zlons = fetch(
        grid.south - ROUGH_DEG - relief.STEP,
        grid.north + ROUGH_DEG + relief.STEP,
        grid.west - ROUGH_DEG - relief.STEP,
        grid.east + ROUGH_DEG + relief.STEP,
        1,
    )
    cells = {name: v[land] for name, v in values.items()}
    cells |= relief_values(heights, zlats, zlons, lats[land], lons[land], grid.res)
    cells["coast_km"] = Coast(fetch).distance_km(lats[land], lons[land])
    cells["lat"], cells["lon"] = lats[land], lons[land]
    cells["height_diff_m"] = np.zeros(int(land.sum()))
    gaps = _check_stations(cfg, stations, cells, land)

    # A cell with temperature but no rainfall (a few coastal cells of the two sources) has
    # no full set of values: it gets no estimate rather than stopping the stage.
    features = feature_matrix(cells)
    complete = np.isfinite(features).all(axis=1)
    offset, se, se_station = model.predict(features[complete])
    for name, part in (("offset", offset), ("se", se), ("se_station", se_station)):
        held = np.full(complete.shape, np.nan)
        held[complete] = part
        full = np.full(land.shape, np.nan, dtype=np.float32)
        full[land] = held
        targets[name][:] = full
    store.finish(path)
    return {
        "corrected": True,
        "stations": len(stations),
        **model.summary(),
        "largest_gap_from_station_table": gaps,
        "cells_without_all_values": int((~complete).sum()),
        "offset_median_c": round(float(np.median(offset)), 2),
        "offset_5th_to_95th_c": [round(float(v), 2) for v in np.percentile(offset, [5, 95])],
        "se_range_c": [round(float(se.min()), 2), round(float(se.max()), 2)],
        "seconds": round(time.monotonic() - started, 1),
    }


def _cell_values(
    cfg: RunConfig,
    fix: TmaxCorrection,
    daily: zarr.Group,
    land: NDArray[np.bool_],
    nights: zarr.Group | None = None,
) -> dict[str, Array]:
    """Work out the values from the daily sources for every cell of the box.

    The daily minimum is read from the run's own copy when ``nights`` is given,
    else from the source.
    """
    dates = store.dates_of(daily)
    years = dates.astype("datetime64[Y]").astype(int) + 1970
    days = np.flatnonzero((years >= fix.first_year) & (years <= fix.last_year))
    tmax, rain = store.array_of(daily, "tmax"), store.array_of(daily, "rainfall")
    if nights is not None:
        tmin = store.array_of(nights, "tmin")
        if tmin.shape != tmax.shape or not np.array_equal(store.dates_of(nights), dates):
            raise CheckFailedError(
                "the copies of minimum and maximum temperature do not hold the same days and cells"
            )
        sums = CellValues(land.shape)
        step = int(tmax.chunks[0])
        for start in range(0, days.size, step):
            block = days[start : start + step]
            span = slice(int(block[0]), int(block[-1]) + 1)
            sums.add(
                decode(np.asarray(tmax[span]), int(tmax.fill_value)),
                decode(np.asarray(tmin[span]), int(tmin.fill_value)),
                decode(np.asarray(rain[span]), int(rain.fill_value)),
                dates[span].astype("datetime64[M]").astype(int) % 12,
            )
        return sums.values()
    cube = open_daily(cfg.sources.tmax.model_copy(update={"variable": "Tmin"}))
    lats = np.asarray(store.array_of(daily, "lat")[:])
    lons = np.asarray(store.array_of(daily, "lon")[:])
    row0 = int(np.argmin(np.abs(cube.lats - lats[0])))
    col0 = int(np.argmin(np.abs(cube.lons - lons[0])))
    rows, cols = slice(row0, row0 + lats.size), slice(col0, col0 + lons.size)
    if not (
        np.allclose(cube.lats[rows], lats, atol=1e-6)
        and np.allclose(cube.lons[cols], lons, atol=1e-6)
    ):
        raise CheckFailedError("the daily minimum's grid does not line up with the daily copy")
    sums = CellValues(land.shape)
    step = int(cube.array.chunks[0])
    throttle = Throttle()
    first_day = int(np.argmin(np.abs(cube.dates - dates[days[0]])))
    for start in range(0, days.size, step):
        block = days[start : start + step]
        span = slice(int(block[0]), int(block[-1]) + 1)
        source_span = slice(first_day + start, first_day + start + block.size)
        if cube.dates[source_span.start] != dates[span.start]:
            raise CheckFailedError("the daily minimum's days do not line up with the daily copy")
        sums.add(
            decode(np.asarray(tmax[span]), int(tmax.fill_value)),
            decode(read_block(cube, source_span, rows, cols, throttle), cube.fill),
            decode(np.asarray(rain[span]), int(rain.fill_value)),
            dates[span].astype("datetime64[M]").astype(int) % 12,
        )
    return sums.values()


def _check_stations(
    cfg: RunConfig,
    stations: list[dict[str, str]],
    cells: Mapping[str, Array],
    land: NDArray[np.bool_],
) -> dict[str, JsonValue]:
    """Compare the values at stations inside the box with the station table."""
    source = open_daily(cfg.sources.tmax).grid()
    grid = cfg.grid()
    first_row = round((source.north - grid.north) / source.res)
    first_col = round((grid.west - source.west) / source.res)
    index = np.full(land.shape, -1)
    index[land] = np.arange(int(land.sum()))
    worst: dict[str, float] = {}
    for row in stations:
        # The same rule as the station table: the cell the station falls in.
        r = math.floor((source.north - float(row["lat"])) / source.res) - first_row
        c = math.floor((float(row["lon"]) - source.west) / source.res) - first_col
        if not (0 <= r < land.shape[0] and 0 <= c < land.shape[1]) or index[r, c] < 0:
            continue
        for name, tolerance in TOLERANCE.items():
            gap = abs(float(cells[name][index[r, c]]) - float(row[name]))
            worst[name] = max(worst.get(name, 0.0), gap)
            if gap > tolerance:
                raise CheckFailedError(
                    f"at station {row['station']} the station table gives {name} = {row[name]}, "
                    f"but this run works out {float(cells[name][index[r, c]]):.3f}. The table "
                    "was made with other sources, years or code: remake it"
                )
    return {name: round(gap, 4) for name, gap in worst.items()}
